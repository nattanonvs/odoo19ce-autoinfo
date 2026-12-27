<#
.SYNOPSIS
    STEP-SYNC : ซิงก์ custom addons จาก canonical (B) ไปยัง deploy tree (C) แล้วตรวจ hash

.DESCRIPTION
    แก้ root cause ของปัญหา "deploy copy ตกยุค" — เช่น od19_sc_core เวอร์ชันเก่า
    ที่ตกค้างใน C ทำให้เมนู "Service Designer" ซ้ำใน App Switcher

      B (canonical / source of truth) : C:\odoo-dev\odoo19\custom_addons
      C (production deploy tree)      : C:\odoo-dev\od19_release\custom_addons
          หมายเหตุ: odoo.conf ชี้ addons_path ไปที่ C จึงต้องให้ C ตรงกับ B เสมอ

    หลักการ:
      - ตรวจ fingerprint (SHA256 ต่อไฟล์) แบบ normalize line-ending (CRLF == LF)
        เพราะความต่าง EOL ไม่มีผลต่อการ deploy และไม่ควรถือเป็น "drift"
      - ถ้า B กับ C ตรงกันอยู่แล้ว จะ "ข้าม" การคัดลอก (ไม่เขียนทับไฟล์โดยไม่จำเป็น)
      - ถ้าไม่ตรง: mirror copy (robocopy /MIR) B -> C แล้วตรวจ hash ซ้ำ
      - ผลลัพธ์เขียนลง log

    ใช้ -DryRun เพื่อดูความต่างโดยไม่คัดลอกจริง

    ข้ามแพลตฟอร์ม: สคริปต์ตรวจ OS เองแล้วเลือกคำสั่งที่เข้ากันได้
    (Windows: robocopy /MIR · Ubuntu/Linux: rsync -a --delete)

    ค่าเริ่มต้น C = โฟลเดอร์พี่น้องของ repo (od19_release/custom_addons) — override ได้ด้วย -TargetRoot

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\STEP-SYNC-Deploy-Odoo19.ps1

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\STEP-SYNC-Deploy-Odoo19.ps1 -DryRun

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\STEP-SYNC-Deploy-Odoo19.ps1 -Modules od19_sc_core, od19_document_hub
#>
param(
    [string[]]$Modules = @('od19_sc_core'),
    [string]$TargetRoot = '',
    [switch]$DryRun,
    [switch]$NoPause
)

$ErrorActionPreference = 'Stop'

$Root = $PSScriptRoot

# โหลดคลังฟังก์ชันข้ามแพลตฟอร์ม (Windows + Ubuntu/Linux)
. (Join-Path $Root "od19-platform.ps1")

$SourceRoot = Join-Path $Root 'custom_addons'          # B : canonical
# C (production deploy tree): ค่าเริ่มต้น = โฟลเดอร์พี่น้อง 'od19_release/custom_addons' ของ repo
if (-not $TargetRoot) {
    $TargetRoot = Join-Path (Join-Path (Split-Path $Root -Parent) 'od19_release') 'custom_addons'
}
$LogDir     = Join-Path $Root 'logs'
$LogPath    = Join-Path $LogDir 'deploy_sync_odoo19.log'

if (-not (Test-Path -LiteralPath $LogDir)) { New-Item -ItemType Directory -Path $LogDir | Out-Null }

function Write-Log([string]$Text, [string]$Color = 'Gray') {
    $stamp = (Get-Date).ToString('yyyy-MM-dd HH:mm:ss')
    Write-Host $Text -ForegroundColor $Color
    Add-Content -LiteralPath $LogPath -Value "[$stamp] $Text"
}

# SHA256 ของเนื้อหาไฟล์ โดย normalize line-ending (CRLF/CR -> LF) สำหรับไฟล์ text
# ไฟล์ binary (พบ NUL byte) จะ hash ตาม byte จริง
function Get-NormalizedHash([string]$Path) {
    $bytes = [System.IO.File]::ReadAllBytes($Path)
    $isBinary = $false
    $limit = [Math]::Min(8000, $bytes.Length)
    for ($i = 0; $i -lt $limit; $i++) { if ($bytes[$i] -eq 0) { $isBinary = $true; break } }
    if ($isBinary) {
        $data = $bytes
    } else {
        $text = [System.Text.Encoding]::UTF8.GetString($bytes)
        $text = $text.Replace("`r`n", "`n").Replace("`r", "`n")
        $data = [System.Text.Encoding]::UTF8.GetBytes($text)
    }
    $sha = [System.Security.Cryptography.SHA256]::Create()
    return ([BitConverter]::ToString($sha.ComputeHash($data))).Replace('-', '')
}

# คืน hashtable: relative-path -> normalized SHA256 (ข้าม __pycache__, *.pyc/*.pyo)
function Get-TreeList([string]$Path) {
    $map = [ordered]@{}
    if (-not (Test-Path -LiteralPath $Path)) { return $map }
    $files = Get-ChildItem -LiteralPath $Path -Recurse -File -Force |
        Where-Object {
            $_.FullName -notmatch '[\\/]__pycache__[\\/]' -and
            $_.Extension -notin @('.pyc', '.pyo')
        } | Sort-Object { $_.FullName }
    foreach ($f in $files) {
        $rel = $f.FullName.Substring($Path.Length).TrimStart('\', '/')
        $map[$rel] = Get-NormalizedHash $f.FullName
    }
    return $map
}

# fingerprint รวมของทั้งโมดูล = SHA256 ของ (path|hash) ทุกไฟล์เรียงตามชื่อ
function Get-TreeHash($Map) {
    $sb = [System.Text.StringBuilder]::new()
    foreach ($k in $Map.Keys) { [void]$sb.AppendLine("$k|$($Map[$k])") }
    $sha = [System.Security.Cryptography.SHA256]::Create()
    $bytes = [System.Text.Encoding]::UTF8.GetBytes($sb.ToString())
    return ([BitConverter]::ToString($sha.ComputeHash($bytes))).Replace('-', '')
}

# คืนรายการความต่างระหว่างสองฝั่ง (เฉพาะที่ควรรู้)
function Compare-Tree($MapA, $MapB) {
    $diffs = @()
    $keys = @($MapA.Keys) + @($MapB.Keys) | Sort-Object -Unique
    foreach ($k in $keys) {
        if (-not $MapB.Contains($k))      { $diffs += "only-in-B : $k" }
        elseif (-not $MapA.Contains($k))  { $diffs += "only-in-C : $k" }
        elseif ($MapA[$k] -ne $MapB[$k])  { $diffs += "differs   : $k" }
    }
    return $diffs
}

# ---- Pre-flight guard (per-module): แต่ละโมดูลที่จะซิงก์ต้องตรง release state (origin/19.0) ----
# เหตุผล: B = working tree ของ repo ที่รันสคริปต์ ซึ่งเปลี่ยนตาม branch ปัจจุบัน
# ถ้าโมดูลใน B ไม่ตรง release state แล้วรัน mirror (robocopy /MIR) จะทับ C (production)
# ด้วยโค้ดที่ยังไม่ merge -> production ย้อนกลับ / ไฟล์ใน C หายไป
# เช็ค "รายโมดูล" (ไม่ใช่ทั้ง HEAD เป๊ะ) เพื่อให้ยังรันได้แม้ checkout อยู่ commit อื่น
# ตราบใดที่โมดูลที่จะซิงก์ไม่มีความต่างจาก origin/19.0
$ExpectedRef = 'origin/19.0'
$RefSpec     = "refs/remotes/$ExpectedRef"
$RefSha = $null
try { $RefSha = "$(& git -C $Root rev-parse --verify --quiet $RefSpec 2>$null)".Trim() } catch { $RefSha = $null }

if ([string]::IsNullOrWhiteSpace($RefSha)) {
    Write-Log "[ยกเลิก] หา ref '$ExpectedRef' ไม่ได้ใน repo นี้ (ยังไม่ fetch?) — รัน: git fetch origin" 'Red'
    if (-not $NoPause) { Read-Host "`nกด Enter เพื่อปิดหน้าต่างนี้" }
    exit 1
}

$DriftModules = @()
foreach ($m in $Modules) {
    $rel = "custom_addons/$m"
    & git -C $Root diff --quiet $ExpectedRef -- $rel 2>$null
    $hasDiff   = ($LASTEXITCODE -ne 0)
    $untracked = "$(& git -C $Root ls-files --others --exclude-standard -- $rel 2>$null)".Trim()
    if ($hasDiff -or $untracked) { $DriftModules += $m }
}
if ($DriftModules.Count -gt 0) {
    Write-Log "[ยกเลิก] โมดูลต่อไปนี้ไม่ตรง release state ($ExpectedRef) — ยังไม่ merge หรือมีไฟล์ค้าง:" 'Red'
    foreach ($m in $DriftModules) { Write-Log "  - $m" 'Red' }
    Write-Log "  ทางแก้: merge ให้ตรง 19.0 ก่อน แล้วลองใหม่ (หรือรันจาก checkout ของ 19.0)" 'Yellow'
    if (-not $NoPause) { Read-Host "`nกด Enter เพื่อปิดหน้าต่างนี้" }
    exit 1
}
Write-Log ("Pre-flight: $($Modules.Count) module(s) ตรง $ExpectedRef (" + $RefSha.Substring(0, 12) + ")") 'Green'

Write-Log "=== STEP-SYNC deploy custom_addons  B -> C ===" 'Cyan'
Write-Log "B (canonical) : $SourceRoot"
Write-Log "C (deploy)    : $TargetRoot"
Write-Log ("Modules       : " + ($Modules -join ', '))
if ($DryRun) { Write-Log "โหมด DryRun : ตรวจความต่างเท่านั้น (ไม่คัดลอก)" 'Yellow' }

if (-not (Test-Path -LiteralPath $TargetRoot)) { throw "ไม่พบ deploy tree (C): $TargetRoot" }

$fail = 0
foreach ($m in $Modules) {
    $src = Join-Path $SourceRoot $m
    $dst = Join-Path $TargetRoot $m

    Write-Log ""
    Write-Log "--- [$m] ---" 'Yellow'

    if (-not (Test-Path -LiteralPath $src)) {
        Write-Log "  [ข้าม] ไม่พบโมดูลต้นทาง B: $src" 'Red'; $fail++; continue
    }

    $srcMap  = Get-TreeList $src
    $srcHash = Get-TreeHash $srcMap
    if ($srcMap.Count -eq 0) {
        Write-Log "  [ยกเลิก] โมดูลต้นทางว่าง (กันลบ target โดยไม่ตั้งใจ)" 'Red'; $fail++; continue
    }

    $dstMap  = Get-TreeList $dst
    $dstHash = Get-TreeHash $dstMap

    # ---- ตรงกันอยู่แล้ว: ไม่ต้องทำอะไร ----
    if ($dstHash -eq $srcHash) {
        Write-Log "  ตรงกันอยู่แล้ว (files=$($srcMap.Count))" 'Green'
        continue
    }

    # ---- มี drift ----
    Write-Log "  ต่างกัน: B files=$($srcMap.Count) vs C files=$($dstMap.Count)" 'Yellow'
    (Compare-Tree $srcMap $dstMap) | ForEach-Object { Write-Log "    $_" 'DarkGray' }

    if ($DryRun) { continue }

    # ---- mirror copy B -> C (Windows: robocopy · Linux: rsync) ----
    $rc = Sync-Od19Directory -Source $src -Destination $dst
    if ($rc -ne 0) {
        Write-Log "  [ผิดพลาด] mirror sync exit=$rc" 'Red'; $fail++; continue
    }
    Write-Log "  mirror sync สำเร็จ"

    # ---- ตรวจ fingerprint หลังซิงก์ ----
    $dstMap  = Get-TreeList $dst
    $dstHash = Get-TreeHash $dstMap
    if ($dstHash -eq $srcHash) {
        Write-Log "  ตรวจ hash: ตรงกัน (files=$($dstMap.Count))" 'Green'
    } else {
        Write-Log "  [ผิดพลาด] hash ไม่ตรงหลังซิงก์" 'Red'
        Write-Log "    B=$($srcHash.Substring(0,12))  C=$($dstHash.Substring(0,12))" 'Red'
        (Compare-Tree $srcMap $dstMap) | ForEach-Object { Write-Log "    $_" 'DarkGray' }
        $fail++
    }
}

Write-Log ""
if ($fail -eq 0) {
    Write-Log "STEP-SYNC เสร็จสิ้น — ทุกโมดูลตรงกัน" 'Green'; $code = 0
} else {
    Write-Log "STEP-SYNC พบปัญหา $fail รายการ" 'Red'; $code = 1
}
Write-Log "log: $LogPath" 'Gray'

if (-not $NoPause) { Read-Host "`nกด Enter เพื่อปิดหน้าต่างนี้" }
exit $code
