# ============================================================
#  STEP-NETWORK : Odoo 19 Network Access Setup (Run as Administrator)
#  Domain: http://pdev-erp.auto-info.com
# ============================================================
#  ใช้ครั้งเดียวต่อเครื่อง (one-time setup): เปิด firewall port 80
#  และเพิ่ม entry ใน hosts file ของเครื่องนี้
#  ไม่ใช่สคริปต์ที่ต้องรันทุกครั้งที่ start Odoo
#
#  Usage:
#  1. Open PowerShell as Administrator
#  2. Run:
#     Set-ExecutionPolicy Bypass -Scope Process -Force
#     & "C:\odoo-dev\odoo19\STEP-NETWORK-Setup-Odoo19.ps1"
# ============================================================

$ErrorActionPreference = "Stop"

# โหลดคลังฟังก์ชันข้ามแพลตฟอร์ม — ตรวจ OS เองแล้วเลือกคำสั่งที่เข้ากันได้
. (Join-Path $PSScriptRoot "od19-platform.ps1")
$Platform = Get-Od19Platform

Write-Host "============================================" -ForegroundColor Cyan
Write-Host "  Odoo 19 Network Access Setup" -ForegroundColor Cyan
Write-Host "  Platform: $Platform" -ForegroundColor Cyan
Write-Host "  Domain: pdev-erp.auto-info.com" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""

# --- Check privileges (Administrator บน Windows · root บน Ubuntu/Linux) ---
if (-not (Test-Od19Administrator)) {
    if ($Platform -eq 'Windows') {
        Write-Host "[ERROR] Please run this script as Administrator!" -ForegroundColor Red
        Write-Host "        Right-click PowerShell -> Run as Administrator" -ForegroundColor Yellow
    } else {
        Write-Host "[ERROR] กรุณารันด้วย sudo / root" -ForegroundColor Red
        Write-Host "        sudo pwsh -File ./STEP-NETWORK-Setup-Odoo19.ps1" -ForegroundColor Yellow
    }
    exit 1
}
Write-Host "[OK] Running with elevated privileges" -ForegroundColor Green
Write-Host ""

# --- 1. Open HTTP Port 80 --- (Windows: Windows Firewall · Ubuntu/Linux: ufw/firewalld)
Write-Host "[1/3] Configuring firewall (Port 80)..." -ForegroundColor Yellow

if ($Platform -eq 'Windows') {
    # Remove old rule if exists
    $existingRule = Get-NetFirewallRule -DisplayName "Odoo19-Nginx-HTTP-80" -ErrorAction SilentlyContinue
    if ($existingRule) {
        Remove-NetFirewallRule -DisplayName "Odoo19-Nginx-HTTP-80" -ErrorAction SilentlyContinue
        Write-Host "      Removed old rule" -ForegroundColor Gray
    }

    New-NetFirewallRule -DisplayName "Odoo19-Nginx-HTTP-80" `
        -Direction Inbound `
        -Protocol TCP `
        -LocalPort 80 `
        -Action Allow `
        -Profile Any `
        -Description "Allow HTTP access to Odoo 19 via nginx reverse proxy" | Out-Null

    Write-Host "      Port 80 opened successfully" -ForegroundColor Green
} else {
    if (Get-Command ufw -ErrorAction SilentlyContinue) {
        & ufw allow 80/tcp | Out-Null
        Write-Host "      ufw: allow 80/tcp" -ForegroundColor Green
        if (-not (& ufw status | Select-String -Pattern 'Status:\s*active')) {
            Write-Host "      [WARN] ufw ยังไม่ active — เปิดด้วย: sudo ufw enable" -ForegroundColor Yellow
        }
    } elseif (Get-Command firewall-cmd -ErrorAction SilentlyContinue) {
        & firewall-cmd --permanent --add-port=80/tcp | Out-Null
        & firewall-cmd --reload | Out-Null
        Write-Host "      firewalld: add port 80/tcp" -ForegroundColor Green
    } else {
        Write-Host "      [WARN] ไม่พบ ufw/firewalld — จัดการ firewall เอง (เช่น เปิด ingress 80/tcp)" -ForegroundColor Yellow
    }
}
Write-Host ""

# --- 2. Add entry to hosts file ---
Write-Host "[2/3] Configuring hosts file (pdev-erp.auto-info.com)..." -ForegroundColor Yellow

$hostsPath = if ($Platform -eq 'Windows') { "$env:SystemRoot\System32\drivers\etc\hosts" } else { "/etc/hosts" }
$hostsContent = Get-Content $hostsPath -Raw

if ($hostsContent -match "pdev-erp\.auto-info\.com") {
    Write-Host "      Entry already exists, skipping" -ForegroundColor Gray
} else {
    $entry = "`n# Odoo 19 PDEV`n127.0.0.1 pdev-erp.auto-info.com`n"
    Add-Content -Path $hostsPath -Value $entry
    Write-Host "      Added: 127.0.0.1 pdev-erp.auto-info.com" -ForegroundColor Green
}
Write-Host ""

# --- 3. Verify connectivity ---
Write-Host "[3/3] Verifying connectivity..." -ForegroundColor Yellow

# Check if nginx is running
$nginxRunning = Get-Process -Name nginx -ErrorAction SilentlyContinue
if ($nginxRunning) {
    Write-Host "      nginx is running (PID: $($nginxRunning[0].Id))" -ForegroundColor Green
} else {
    Write-Host "      [WARN] nginx is NOT running!" -ForegroundColor Red
    Write-Host "      ใช้สคริปต์ STEP-3-Start-Odoo19.ps1 เพื่อ start nginx" -ForegroundColor Yellow
}

# Test access via domain
try {
    $response = Invoke-WebRequest -Uri "http://pdev-erp.auto-info.com/web" -UseBasicParsing -TimeoutSec 10
    Write-Host "      Access OK (Status: $($response.StatusCode))" -ForegroundColor Green
} catch {
    Write-Host "      [WARN] Cannot access: $($_.Exception.Message)" -ForegroundColor Red
}
Write-Host ""

# --- Summary ---
Write-Host "============================================" -ForegroundColor Cyan
Write-Host "  Setup Summary" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "  [OK] Firewall Port 80 opened" -ForegroundColor Green
Write-Host "  [OK] hosts file configured (this machine)" -ForegroundColor Green
Write-Host ""
Write-Host "  For other machines on the network:" -ForegroundColor Yellow
Write-Host "  -------------------------------------------"
Write-Host "  Option 1 (Recommended): Add DNS A Record" -ForegroundColor White
Write-Host "    On company DNS server, add:" -ForegroundColor White
Write-Host "    pdev-erp.auto-info.com  ->  IP of this machine" -ForegroundColor White
Write-Host "    (Current IP: 172.20.1.166 or 10.99.99.6)" -ForegroundColor Gray
Write-Host ""
Write-Host "  Option 2: Edit hosts file on each client" -ForegroundColor White
Write-Host "    Add this line to the client hosts file (Windows: C:\Windows\System32\drivers\etc\hosts · Ubuntu/Linux: /etc/hosts)" -ForegroundColor White
Write-Host "    172.20.1.166 pdev-erp.auto-info.com" -ForegroundColor White
Write-Host "    (use the IP matching your network)" -ForegroundColor Gray
Write-Host ""
Write-Host "  Access URL: http://pdev-erp.auto-info.com" -ForegroundColor Green
Write-Host ""
Write-Host "Setup complete. You can close this window." -ForegroundColor Cyan
