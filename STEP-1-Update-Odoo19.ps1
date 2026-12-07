<#
.SYNOPSIS
    STEP-1 : Update โมดูล Odoo 19 (ค่าเริ่มต้นฐานข้อมูล odoo19_pdev)

.DESCRIPTION
    หารายชื่อโมดูลที่จะ update แบบ dynamic จากข้อมูลจริง ไม่ต้องแก้รายชื่อในไฟล์:
      1. query ฐานข้อมูลเป้าหมาย เอาโมดูลที่ state = 'installed'
      2. ตัดเอาเฉพาะโมดูลที่มีโฟลเดอร์อยู่ใน custom_addons (โมดูลที่โปรเจกต์พัฒนเอง)
      3. สั่ง update แบบ batch เดียว: odoo-bin -u <list> --stop-after-init

    ฐานข้อมูลที่รองรับ: odoo19_pdev (ค่าเริ่มต้น), odoo19_puat และ odoo19_hist
    ถ้าไม่ระบุ -Database จะแสดงเมนูให้เลือก (ข้ามเมนูและใช้ค่าเริ่มต้นเมื่อสั่ง -NoPause)

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\STEP-1-Update-Odoo19.ps1

.EXAMPLE
    # ข้าม git pull (update จากโค้ดบนเครื่องปัจจุบัน)
    powershell -ExecutionPolicy Bypass -File .\STEP-1-Update-Odoo19.ps1 -NoGit

.EXAMPLE
    # เลือกฐานข้อมูลปลายทางชัดเจน (ไม่ต้องผ่านเมนู)
    powershell -ExecutionPolicy Bypass -File .\STEP-1-Update-Odoo19.ps1 -Database odoo19_puat
#>
param(
    [string]$Branch = "19.0",
    [string]$Database = "",
    [switch]$NoGit,
    [switch]$NoPause
)

$ErrorActionPreference = "Stop"

# ===================== ค่าคงที่ของโปรเจกต์ =====================
$Root         = $PSScriptRoot
$AllowedDatabases = @("odoo19_pdev", "odoo19_puat", "odoo19_hist")  # ฐานข้อมูลที่อนุญาตให้ใช้
$Python       = Join-Path $Root "venv19\Scripts\python.exe"
$OdooBin      = Join-Path $Root "odoo-bin"
$Config       = Join-Path $Root "odoo.conf"
$CustomAddons = Join-Path $Root "custom_addons"
$TotalSteps   = 3

function Write-Step([int]$No, [string]$Text) {
    Write-Host "`n[$No/$TotalSteps] $Text" -ForegroundColor Yellow
}

function Read-OdooConf {
    $values = @{}
    if (Test-Path -LiteralPath $Config) {
        foreach ($line in Get-Content -LiteralPath $Config) {
            if ($line -match '^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$') {
                $values[$Matches[1]] = $Matches[2].Trim()
            }
        }
    }
    return $values
}

function Get-PsqlPath {
    $pgRoot = Get-ChildItem 'C:\Program Files\PostgreSQL' -Directory -ErrorAction SilentlyContinue |
        Sort-Object Name -Descending | Select-Object -First 1
    if (-not $pgRoot) { return $null }
    $exe = Join-Path $pgRoot.FullName 'bin\psql.exe'
    if (Test-Path -LiteralPath $exe) { return $exe }
    return $null
}

function Get-InstalledModules([string]$Psql, [string]$User, [string]$Password) {
    $env:PGPASSWORD = $Password
    try {
        $rows = & $Psql -U $User -h localhost -d $Database -t -A -c "SELECT name FROM ir_module_module WHERE state = 'installed' ORDER BY name"
        $code = $LASTEXITCODE
    } finally {
        Remove-Item Env:\PGPASSWORD -ErrorAction SilentlyContinue
    }
    if ($code -ne 0) { throw "query ir_module_module ล้มเหลว (exit $code)" }
    return @($rows | ForEach-Object { $_.Trim() } | Where-Object { $_ })
}

function Get-CustomModules {
    return @(Get-ChildItem -LiteralPath $CustomAddons -Directory |
        Where-Object { Test-Path (Join-Path $_.FullName '__manifest__.py') } |
        Select-Object -ExpandProperty Name)
}

function Assert-OdooStopped([int]$HttpPort) {
    if (Get-NetTCPConnection -LocalPort $HttpPort -State Listen -ErrorAction SilentlyContinue) {
        throw "Odoo กำลังรันอยู่ที่ port $HttpPort - กรุณาหยุด Odoo ก่อน แล้วรัน STEP-1 อีกครั้ง"
    }
}

function Resolve-TargetDatabase([string]$Value, [bool]$NonInteractive) {
    # -Database ที่ระบุมาตรง ๆ : ต้องเป็นหนึ่งใน $AllowedDatabases เท่านั้น
    if ($Value) {
        $match = $AllowedDatabases | Where-Object { $_ -ieq $Value.Trim() } | Select-Object -First 1
        if (-not $match) {
            throw "ฐานข้อมูล '$Value' ไม่ได้รับอนุญาต - ต้องเป็นหนึ่งใน: $($AllowedDatabases -join ', ')"
        }
        return $match
    }
    # ไม่ระบุ + โหมดไม่ถาม (เช่น Task Scheduler/STEP-ALL) : ใช้ค่าเริ่มต้น
    if ($NonInteractive) { return $AllowedDatabases[0] }
    # ไม่ระบุ + โหมดโต้ตอบ : แสดงเมนูให้เลือก
    Write-Host "`nเลือกฐานข้อมูลเป้าหมาย:" -ForegroundColor Cyan
    for ($i = 0; $i -lt $AllowedDatabases.Count; $i++) {
        $suffix = if ($i -eq 0) { "  (ค่าเริ่มต้น)" } else { "" }
        Write-Host ("  [{0}] {1}{2}" -f ($i + 1), $AllowedDatabases[$i], $suffix) -ForegroundColor Gray
    }
    while ($true) {
        $ans = Read-Host "`nกรุณาเลือก (1-$($AllowedDatabases.Count)) [Enter = 1]"
        if (-not $ans) { return $AllowedDatabases[0] }
        $n = 0
        if ([int]::TryParse($ans.Trim(), [ref]$n) -and $n -ge 1 -and $n -le $AllowedDatabases.Count) {
            return $AllowedDatabases[$n - 1]
        }
        Write-Host "  ป้อนไม่ถูกต้อง - เลือกได้เฉพาะ 1-$($AllowedDatabases.Count)" -ForegroundColor Yellow
    }
}

function Invoke-Git([string[]]$GitArgs) {
    $prev = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    & git -C $Root @GitArgs 2>&1 | ForEach-Object { Write-Host "  $_" }
    $code = $LASTEXITCODE
    $ErrorActionPreference = $prev
    if ($code -ne 0) { throw "git $($GitArgs -join ' ') ล้มเหลว (exit $code)" }
}

try {
    $Database = Resolve-TargetDatabase -Value $Database -NonInteractive $NoPause

    Write-Host "========================================" -ForegroundColor Cyan
    Write-Host "  STEP-1 : Update โมดูล Odoo 19" -ForegroundColor Cyan
    Write-Host "  Database : $Database" -ForegroundColor Cyan
    Write-Host "========================================" -ForegroundColor Cyan

    foreach ($path in @($Python, $OdooBin, $Config, $CustomAddons)) {
        if (-not (Test-Path -LiteralPath $path)) { throw "ไม่พบไฟล์/โฟลเดอร์ที่จำเป็น: $path" }
    }

    # ---------- 1. หาโมดูลที่จะ update จากฐานข้อมูลจริง ----------
    Write-Step 1 "ตรวจรายชื่อโมดูลจากฐานข้อมูล $Database ..."

    $psql = Get-PsqlPath
    if (-not $psql) { throw "ไม่พบ psql.exe - ตรวจสอบการติดตั้ง PostgreSQL" }

    $conf   = Read-OdooConf
    $dbUser = 'odoo'
    $dbPass = ''
    if ($conf.ContainsKey('db_user'))     { $dbUser = $conf['db_user'] }
    if ($conf.ContainsKey('db_password')) { $dbPass = $conf['db_password'] }

    Assert-OdooStopped ([int]($(if ($conf.ContainsKey('http_port')) { $conf['http_port'] } else { 8070 })))

    $installed     = Get-InstalledModules -Psql $psql -User $dbUser -Password $dbPass
    $customModules = Get-CustomModules
    $toUpdate      = @($customModules | Where-Object { $installed -contains $_ } | Sort-Object)
    $notInstalled  = @($customModules | Where-Object { $installed -notcontains $_ } | Sort-Object)

    Write-Host "  โมดูลใน custom_addons      : $($customModules.Count)"
    Write-Host "  ติดตั้งแล้ว (จะ update)     : $($toUpdate.Count)" -ForegroundColor Green
    Write-Host "  ยังไม่ติดตั้ง (ใช้ STEP-2)  : $($notInstalled.Count)" -ForegroundColor DarkYellow
    if ($notInstalled.Count -gt 0) {
        Write-Host "    $($notInstalled -join ', ')" -ForegroundColor DarkGray
    }
    if ($toUpdate.Count -eq 0) { throw "ไม่พบโมดูลที่ต้อง update ในฐานข้อมูล $Database" }
    $toUpdate | ForEach-Object { Write-Host "    - $_" -ForegroundColor Gray }

    # ---------- 2. git (ถ้าไม่สั่งข้าม) ----------
    if ($NoGit) {
        Write-Step 2 "ข้าม git pull (-NoGit)"
    } else {
        Write-Step 2 "git pull origin $Branch + submodule update"
        Invoke-Git @('pull', 'origin', $Branch)
        Invoke-Git @('submodule', 'update', '--init', '--recursive')
    }

    # ---------- 3. update ----------
    Write-Step 3 "update $($toUpdate.Count) โมดูล (--stop-after-init)"
    $list = $toUpdate -join ","
    & $Python $OdooBin -c $Config -d $Database -u $list --stop-after-init
    if ($LASTEXITCODE -ne 0) { throw "update ล้มเหลว (exit $LASTEXITCODE)" }

    Write-Host "`nSTEP-1 เสร็จสิ้นสมบูรณ์ (Database: $Database)" -ForegroundColor Green
} catch {
    Write-Host "`n[ERROR] $($_.Exception.Message)" -ForegroundColor Red
    if ($NoPause) { throw }
    exit 1
} finally {
    if (-not $NoPause) { Read-Host "`nกด Enter เพื่อปิดหน้าต่างนี้" }
}
