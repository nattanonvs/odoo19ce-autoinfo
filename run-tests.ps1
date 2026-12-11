<#
.SYNOPSIS
    รัน unit test ของโมดูล Odoo 19 บน data-dir แยก (isolated) เพื่อผลลัพธ์ที่ deterministic

.DESCRIPTION
    ปัญหาเดิม: session store ที่ (data_dir)\sessions มี shard บางโฟลเดอร์ที่เขียนไม่ได้
    (ACL/owner mismatch บน Windows) ทำให้ session บางครั้งหายไป -> เกิด "Session expired"
    แบบสุ่มในชุดเทสต์ HttpCase

    ค่าเริ่มต้นของ --data-dir จึงดึงจาก odoo.conf (data_dir) ให้ตรงกับฐานข้อมูลจริง
    เพื่อไม่ให้ asset bundle ที่เขียนลง DB ชี้ไปไฟล์คนละ filestore แล้วเกิด 404 / จอขาว
    (ถ้าต้องการ data-dir แยก ให้ส่ง -DataDir เอง)

    ค่าเริ่มต้น: รันเทสต์กับฐานข้อมูลหลักทั้ง 3 (odoo19_pdev, odoo19_puat และ odoo19_hist)
    วนอัตโนมัติทีละฐานข้อมูล ถ้าต้องการเจาะจง ให้ส่ง -Database เอง
    ข้อกำหนด: ต้องไม่มี Odoo server ตัวอื่นจับพอร์ตเทสต์อยู่

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\run-tests.ps1 -Module od19_website

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\run-tests.ps1 -Module od19_approval_center,od19_website

.EXAMPLE
    # เจาะจงฐานข้อมูลเดียว
    powershell -ExecutionPolicy Bypass -File .\run-tests.ps1 -Module od19_website -Database odoo19_pdev

.EXAMPLE
    # ล้าง session store แยกก่อนรัน เพื่อเริ่มจากศูนย์
    powershell -ExecutionPolicy Bypass -File .\run-tests.ps1 -Module od19_website -Clean
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true, Position = 0)]
    [string[]]$Module,

    [string[]]$Database,
    [string]$DbFilter,
    [string]$DataDir,
    [int]$HttpPort = 8075,
    [string]$LogFile,
    [switch]$Clean
)

$ErrorActionPreference = 'Stop'

$Root    = $PSScriptRoot
$Config  = Join-Path $Root 'odoo.conf'
$Python  = Join-Path $Root 'venv19\Scripts\python.exe'
$OdooBin = Join-Path $Root 'odoo-bin'
$sep     = '=' * 64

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
$conf = Read-OdooConf

# ค่าเริ่มต้น: รันเทสต์กับฐานข้อมูลหลักทั้ง 3 (odoo19_pdev, odoo19_puat, odoo19_hist)
# ถ้าระบุ -Database เอง จะรันเฉพาะรายการที่ระบุ (วนทีละฐานข้อมูล)
$Databases = if ($Database) { $Database } else { @('odoo19_pdev', 'odoo19_puat', 'odoo19_hist') }
if (-not $DataDir) {
    # ให้ --data-dir ตรงกับ data_dir ที่ odoo.conf ใช้กับ DB จริง
    # ป้องกัน asset bundle เขียนลง DB แต่ไฟล์ไปอยู่คนละ filestore -> 404 -> จอขาว
    $DataDir = if ($conf['data_dir']) { $conf['data_dir'] } else { Join-Path $Root 'data' }
}
if (-not $LogFile) { $LogFile = Join-Path $Root 'data_test_run.log' }

$testTags = ($Module | ForEach-Object { '/' + $_ }) -join ','

foreach ($p in @($Python, $OdooBin, $Config)) {
    if (-not (Test-Path -LiteralPath $p)) { throw "ไม่พบไฟล์ที่จำเป็น: $p" }
}

$busy = Get-NetTCPConnection -State Listen -LocalPort $HttpPort -ErrorAction SilentlyContinue
if ($busy) {
    throw ("พอร์ต {0} ถูกใช้อยู่ (pid {1}) — ปิด server ตัวนั้น หรือใช้ -HttpPort อื่น" -f $HttpPort, $busy[0].OwningProcess)
}

if (-not (Test-Path -LiteralPath $DataDir)) {
    New-Item -ItemType Directory -Path $DataDir -Force | Out-Null
    Write-Host ("  created data-dir: {0}" -f $DataDir) -ForegroundColor DarkGray
}
if ($Clean) {
    $sess = Join-Path $DataDir 'sessions'
    if (Test-Path -LiteralPath $sess) {
        Remove-Item -LiteralPath $sess -Recurse -Force
        Write-Host '  cleared isolated session store (-Clean)' -ForegroundColor DarkGray
    }
}

$overall = 0
foreach ($db in $Databases) {
    # odoo.conf จำกัด dbfilter ให้เฉพาะ DB แชร์ (pdev/puat/hist) ทำให้ DB ทดสอบส่วนตัว
    # ถูกปฏิเสธตอนล็อกอิน (HttpCase ได้ 404) จึง override ให้ตรงกับ DB ที่กำลังเทสต์เสมอ
    $dbFilter = if ($DbFilter) { $DbFilter } else { '^' + [regex]::Escape($db) + '$' }

    Write-Host $sep
    Write-Host ' Odoo 19 - isolated test run' -ForegroundColor Cyan
    Write-Host $sep
    Write-Host ("  modules   : {0}" -f ($Module -join ', '))
    Write-Host ("  test-tags : {0}" -f $testTags)
    Write-Host ("  database  : {0}" -f $db)
    Write-Host ("  db-filter : {0}" -f $dbFilter)
    Write-Host ("  data-dir  : {0}" -f $DataDir)
    Write-Host ("  http-port : {0}" -f $HttpPort)
    Write-Host ("  log       : {0}" -f $LogFile)

    $odooArgs = @(
        $OdooBin, '-c', $Config,
        '-d', $db,
        '--db-filter', $dbFilter,
        '-u', ($Module -join ','),
        '--data-dir', $DataDir,
        '--http-port', $HttpPort,
        '--test-enable',
        '--test-tags', $testTags,
        '--stop-after-init',
        '--logfile', $LogFile
    )
    Write-Host "`n> $Python $($odooArgs -join ' ')" -ForegroundColor DarkGray
    & $Python @odooArgs
    $code = $LASTEXITCODE
    if ($code -ne 0) { $overall = $code }

    Write-Host "`n$sep"
    $result = Select-String -LiteralPath $LogFile -Pattern 'tests\.result:.*?of \d+ tests' -ErrorAction SilentlyContinue |
        Select-Object -Last 1
    if ($result) {
        Write-Host ("  {0}" -f $result.Line.Trim()) -ForegroundColor Green
    } else {
        Write-Host '  ไม่พบสรุปผลใน log — เปิดดู log เพื่อตรวจสอบ' -ForegroundColor Yellow
    }
    Write-Host ("  database  : {0}" -f $db)
    Write-Host ("  exit code : {0}" -f $code)
    Write-Host $sep
}

exit $overall
