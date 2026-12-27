<#
.SYNOPSIS
    STEP-STOP : หยุด Odoo 19 (+ Nginx) อย่างเป็นระเบียบ (Windows + Ubuntu)

.DESCRIPTION
    คู่ตรงข้ามของ STEP-3-Start-Odoo19.ps1 — ใช้หยุดสแตกที่ STEP-3 เริ่มไว้

    ขั้นตอน:
      [1/3] หยุด Odoo server (python odoo-bin) + process ที่จับพอร์ต Odoo
      [2/3] หยุด Nginx (port 80)
      [3/3] หยุด PostgreSQL service (เฉพาะเมื่อระบุ -StopPostgres)

    ค่าเริ่มต้นไม่แตะ PostgreSQL — ฐานข้อมูลยังเปิดให้บริการ/สำรองข้อมูลได้ตามปกติ
    (ใช้ -StopPostgres เมื่อต้องการหยุดทั้งสแตกจริง ๆ เช่นก่อนปิดเครื่อง)

    ข้ามแพลตฟอร์ม: สคริปต์ตรวจ OS เอง (Get-Od19Platform ใน od19-platform.ps1)
    แล้วเลือกใช้คำสั่งที่เข้ากันได้ — Windows (Get-CimInstance / Stop-Process / Get-Service)
    หรือ Ubuntu/Linux (ps / kill / systemctl)

    หมายเหตุ Nginx (Windows): ถ้า nginx ถูกสตาร์ทด้วยสิทธิ์ผู้ดูแล (elevated) การ Stop-Process จากเชลล์
    ปกติจะได้ "Access is denied" — สคริปต์จะเตือนและถือว่าไม่ใช่ fatal (STEP-3 ใช้ nginx ที่รันอยู่ต่อได้
    เพราะ nginx เป็นเพียง reverse proxy) ถ้าต้องการหยุดจริง ให้รันจากเชลล์ Administrator
    หรือเพิ่มสวิตช์ -ElevateNginx (จะยกระดับสิทธิ์ผ่าน UAC)

    ข้อกำหนดของโปรเจกต์: ให้บริการฐานข้อมูล odoo19_pdev และ odoo19_hist

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\STEP-STOP-Odoo19.ps1

.EXAMPLE
    # หยุดทั้งสแตก รวม PostgreSQL
    powershell -ExecutionPolicy Bypass -File .\STEP-STOP-Odoo19.ps1 -StopPostgres

.EXAMPLE
    # เรียกจากสคริปต์อื่น / Task Scheduler (ไม่ต้องรอกด Enter)
    powershell -ExecutionPolicy Bypass -File .\STEP-STOP-Odoo19.ps1 -NoPause
#>
param(
    [switch]$StopPostgres,
    [switch]$KeepNginx,
    [switch]$ElevateNginx,
    [switch]$NoPause
)

$ErrorActionPreference = "Continue"   # ทำงานกับ service/process ภายนอก: จัดการ error แบบ explicit

# ===================== ค่าคงที่ของโปรเจกต์ =====================
$Root = $PSScriptRoot

# โหลดคลังฟังก์ชันข้ามแพลตฟอร์ม
. (Join-Path $Root "od19-platform.ps1")

$Config     = Join-Path $Root "odoo.conf"
# ชื่อ service PostgreSQL ต่างกันตาม OS (Windows = service เดียวของโปรเจกต์ · Ubuntu = unit ของ systemd)
$PgService  = if ((Get-Od19Platform) -eq 'Windows') { "postgresql-x64-16" } else { "postgresql" }
$TotalSteps = 3

function Write-Step([int]$No, [string]$Text) {
    Write-Host "`n[$No/$TotalSteps] $Text" -ForegroundColor Yellow
}

function Wait-PortFree([int[]]$Ports, [int]$MaxSeconds = 10) {
    foreach ($port in $Ports | Select-Object -Unique) {
        for ($i = 0; $i -lt $MaxSeconds; $i++) {
            if (-not (Test-Od19Port $port)) { break }
            Start-Sleep -Seconds 1
        }
        if (Test-Od19Port $port) {
            $left = (Get-Od19PortHolders -Port $port) -join ', '
            if (-not $left) { $left = "(ตรวจ PID ไม่ได้)" }
            Write-Host "  เตือน: port $port ยังถูกจับอยู่ (PID $left)" -ForegroundColor Yellow
        }
    }
}

$conf       = Read-Od19Conf -Config $Config
$httpPort   = 8070
$geventPort = 8072
if ($conf.ContainsKey('http_port')   -and $conf['http_port'])   { $httpPort   = [int]$conf['http_port'] }
if ($conf.ContainsKey('gevent_port') -and $conf['gevent_port']) { $geventPort = [int]$conf['gevent_port'] }

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  STEP-STOP : หยุด Odoo 19" -ForegroundColor Cyan
Write-Host "  Platform  : $(Get-Od19Platform)" -ForegroundColor Cyan
Write-Host "  HTTP port : $httpPort  |  gevent : $geventPort" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

$exitCode = 0

# ==========================================================================
# 1. หยุด Odoo server
# ==========================================================================
Write-Step 1 "หยุด Odoo server (python odoo-bin) และ process ที่จับพอร์ต Odoo"

# 1a. ปิด Odoo server (python odoo-bin) ทุกตัว
$odooProcs = @(Get-Od19OdooProcesses -Root $Root)
if ($odooProcs.Count -gt 0) {
    Stop-Od19OdooProcesses -Root $Root
} else {
    Write-Host "  ไม่พบ Odoo process ที่รันอยู่" -ForegroundColor Gray
}

# 1b. ปิด process ที่ยังจับพอร์ต Odoo อยู่ (8069 legacy / http_port / gevent_port)
Stop-Od19PortHolders -Ports @(8069, $httpPort, $geventPort)

# 1c. รอจนพอร์ต Odoo ว่างจริง — ยืนยันผลการหยุด
Wait-PortFree @($httpPort, $geventPort)
if (Test-Od19Port $httpPort) { $exitCode = 1 }

# ==========================================================================
# 2. หยุด Nginx
# ==========================================================================
Write-Step 2 "หยุด Nginx (port 80)"

if ($KeepNginx) {
    Write-Host "  ข้ามการหยุด Nginx (-KeepNginx)" -ForegroundColor Gray
} else {
    $nginxProcs = @(Get-Od19NginxProcesses)
    if ($nginxProcs.Count -eq 0) {
        Write-Host "  ไม่พบ Nginx ที่รันอยู่" -ForegroundColor Gray
    } else {
        Stop-Od19NginxProcesses -Quiet
        # รอจน nginx หายทั้งหมดจริง (สูงสุด 10 วินาที) — worker สืบทอด listening socket จาก master
        for ($i = 0; $i -lt 10; $i++) {
            if ((Get-Od19NginxProcesses).Count -eq 0) { break }
            Start-Sleep -Seconds 1
        }
        $nginxLeft = @(Get-Od19NginxProcesses)

        # ยังไม่หลุด: สาเหตุที่พบบ่อยที่สุดคือ nginx ถูกสตาร์ทด้วยสิทธิ์ผู้ดูแล (elevated) — เฉพาะ Windows
        if ($nginxLeft.Count -gt 0 -and $ElevateNginx -and (Get-Od19Platform) -eq 'Windows' -and -not (Test-Od19Administrator)) {
            Write-Host "  nginx ยังค้าง - ลองหยุดแบบยกระดับสิทธิ์ (จะขึ้นหน้าต่าง UAC)" -ForegroundColor Yellow
            try {
                $p = Start-Process -FilePath "taskkill" -ArgumentList "/F", "/IM", "nginx.exe", "/T" `
                        -Verb RunAs -PassThru -ErrorAction Stop
                if (-not $p.WaitForExit(20000)) { $p | Stop-Process -Force -ErrorAction SilentlyContinue }
            } catch {
                Write-Host "  ยกระดับสิทธิ์ไม่สำเร็จ (UAC ถูกปฏิเสธ): $($_.Exception.Message)" -ForegroundColor Yellow
            }
            for ($i = 0; $i -lt 5; $i++) {
                if ((Get-Od19NginxProcesses).Count -eq 0) { break }
                Start-Sleep -Seconds 1
            }
            $nginxLeft = @(Get-Od19NginxProcesses)
        }

        if ($nginxLeft.Count -gt 0) {
            # nginx ค้างอยู่ = เตือนเท่านั้น ไม่นับเป็น fatal
            # เพราะ STEP-3 มองว่า "nginx รันอยู่แล้ว" ก็เพียงพอสำหรับรีสตาร์ท Odoo (nginx เป็นเพียง reverse proxy ไปยังพอร์ต Odoo)
            Write-Host "  เตือน: ยังมี nginx ค้างอยู่ (PID $(($nginxLeft.Id) -join ', ')) - ไม่หยุดสแตก Odoo" -ForegroundColor Yellow
            if ((Get-Od19Platform) -eq 'Windows') {
                Write-Host "         สาเหตุที่พบบ่อย: nginx รันด้วยสิทธิ์ผู้ดูแล (elevated)" -ForegroundColor DarkGray
                Write-Host "         วิธีหยุด: รัน STEP-STOP จากเชลล์ Administrator หรือใช้ -ElevateNginx" -ForegroundColor DarkGray
            } else {
                Write-Host "         วิธีหยุด: รันด้วยสิทธิ์ root (sudo pwsh -File .\STEP-STOP-Odoo19.ps1)" -ForegroundColor DarkGray
            }
        } else {
            Write-Host "  Nginx: Stopped" -ForegroundColor Green
        }
    }
}

# ==========================================================================
# 3. หยุด PostgreSQL (ทางเลือก)
# ==========================================================================
Write-Step 3 "หยุด PostgreSQL ($PgService)"

if ($StopPostgres) {
    $status = Get-Od19PostgresStatus -Service $PgService
    if ($status -eq 'Unknown') {
        Write-Host "  ไม่พบ service '$PgService' - ข้ามขั้นตอนนี้" -ForegroundColor Yellow
    } elseif ($status -eq "Stopped") {
        Write-Host "  PostgreSQL: Stopped อยู่แล้ว" -ForegroundColor Green
    } else {
        Write-Host "  กำลังหยุด PostgreSQL..." -ForegroundColor Yellow
        Stop-Od19Postgres -Service $PgService
        for ($i = 0; $i -lt 10; $i++) {
            if ((Get-Od19PostgresStatus -Service $PgService) -eq "Stopped") { break }
            Start-Sleep -Seconds 1
        }
        if ((Get-Od19PostgresStatus -Service $PgService) -eq "Stopped") {
            Write-Host "  PostgreSQL: Stopped" -ForegroundColor Green
        } else {
            Write-Host "  PostgreSQL: หยุดไม่สำเร็จ" -ForegroundColor Red
            $exitCode = 1
        }
    }
} else {
    Write-Host "  ไม่หยุด PostgreSQL (ค่าเริ่มต้น) - ใช้ -StopPostgres ถ้าต้องการหยุดด้วย" -ForegroundColor Gray
}

# ==========================================================================
# สรุปผล
# ==========================================================================
Write-Host "`n========================================" -ForegroundColor Cyan
if ($exitCode -eq 0) { Write-Host "  STEP-STOP เสร็จสิ้นสมบูรณ์" -ForegroundColor Green }
else { Write-Host "  STEP-STOP เสร็จสิ้น แต่มีบางรายการยังค้างอยู่" -ForegroundColor Red }
Write-Host "========================================" -ForegroundColor Cyan

if (-not $NoPause) { Read-Host "`nกด Enter เพื่อปิดหน้าต่างนี้" }
exit $exitCode
