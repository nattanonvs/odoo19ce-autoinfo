<#
.SYNOPSIS
    od19-platform : คลังฟังก์ชันกลางสำหรับสคริปต์ Odoo 19 (Windows + Ubuntu/Linux)

.DESCRIPTION
    รวมคำสั่งที่ "ต่างกันตามระบบปฏิบัติการ" ไว้ที่เดียว สคริปต์อื่น dot-source ไฟล์นี้แล้ว
    เรียกใช้ฟังก์ชันกลาง โดยไม่ต้องสนใจว่าเครื่องที่รันเป็น Windows หรือ Ubuntu (Linux)
    ตัวสคริปต์จะตรวจ OS เองผ่าน Get-Od19Platform แล้วเลือกใช้คำสั่งที่เข้ากันได้กับเครื่องนั้น

    วิธีใช้ (ในสคริปต์อื่น):
        . "$PSScriptRoot\od19-platform.ps1"
        $plat = Get-Od19Platform
        $py   = Get-Od19PythonPath -Root $PSScriptRoot

    ฟังก์ชันที่ให้บริการ
      กลุ่มแพลตฟอร์ม / ค่าพื้นฐาน
        Get-Od19Platform              : 'Windows' | 'Linux' | 'macOS'
        Get-Od19PythonPath            : ที่อยู่ python ของ venv19
        Get-Od19PsqlPath              : ที่อยู่ psql
        Get-Od19PathSeparator         : ตัวคั่น PATH (Windows ';' · Linux ':')
        Get-Od19PwshCommand           : คำสั่งเรียก PowerShell ลูก (Windows: powershell · Linux: pwsh)
        Sync-Od19Directory            : mirror-sync โฟลเดอร์ (Windows: robocopy · Linux: rsync)
        Add-Od19PgToolsToPath         : เติม path ของ pg tools (pg_dump/psql/pg_restore) เข้า $env:PATH
        Read-Od19Conf                 : อ่าน odoo.conf -> hashtable
        Test-Od19Administrator        : ตรวจสิทธิ์ผู้ดูแล (Windows) / root (Linux)

      กลุ่มพอร์ต / process
        Test-Od19Port                 : พอร์ตมี process จริงฟังอยู่หรือไม่
        Get-Od19PortHolders           : PID ทั้งหมดที่จับพอร์ต (ทุก TCP state)
        Stop-Od19PortHolders          : ปิด process ที่จับพอร์ต
        Get-Od19OdooProcesses         : process odoo-bin ที่รันอยู่
        Stop-Od19OdooProcesses        : ปิด process odoo-bin
        Get-Od19NginxProcesses        : process nginx
        Stop-Od19NginxProcesses       : ปิด process nginx

      กลุ่ม PostgreSQL
        Get-Od19PostgresStatus        : 'Running' | 'Stopped' | 'Unknown'
        Start-Od19Postgres            : เริ่ม PostgreSQL
        Stop-Od19Postgres             : หยุด PostgreSQL
        Get-Od19PostgresOtherServices : service PostgreSQL อื่นที่ยังรัน (Windows)

      กลุ่มอื่น ๆ
        Start-Od19DetachedProcess     : เริ่ม process แบบ detached (ไม่ตายเมื่อปิด terminal)
        Test-Od19Http                 : ตรวจว่า URL ตอบ HTTP 200
#>

# ==========================================================================
# กลุ่มแพลตฟอร์ม / ค่าพื้นฐาน
# ==========================================================================

function Get-Od19Platform {
    <# คืนค่า 'Windows' | 'Linux' | 'macOS' #>
    if ($IsWindows -or ($env:OS -eq 'Windows_NT')) { return 'Windows' }
    if ($IsLinux)   { return 'Linux' }
    if ($IsMacOS)   { return 'macOS' }
    # fallback สำหรับ Windows PowerShell 5.1 ที่ไม่มีตัวแปร $Is*
    if ([System.Environment]::OSVersion.Platform -eq [System.PlatformID]::Win32NT) { return 'Windows' }
    return 'Linux'
}

function Get-Od19PythonPath {
    <# ที่อยู่ python ของ venv19 (Windows: Scripts\python.exe · Linux: bin/python) #>
    param([Parameter(Mandatory)][string]$Root)
    if ((Get-Od19Platform) -eq 'Windows') { return (Join-Path $Root 'venv19\Scripts\python.exe') }
    return (Join-Path $Root 'venv19/bin/python')
}

function Get-Od19PsqlPath {
    <# ที่อยู่ psql (Windows: C:\Program Files\PostgreSQL\<ver>\bin\psql.exe · Linux: which psql) #>
    if ((Get-Od19Platform) -eq 'Windows') {
        $pgRoot = Get-ChildItem 'C:\Program Files\PostgreSQL' -Directory -ErrorAction SilentlyContinue |
            Sort-Object Name -Descending | Select-Object -First 1
        if (-not $pgRoot) { return $null }
        $exe = Join-Path $pgRoot.FullName 'bin\psql.exe'
        if (Test-Path -LiteralPath $exe) { return $exe }
        return $null
    }
    $cmd = Get-Command psql -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    # fallback: path แบบระบุเวอร์ชันบน Debian/Ubuntu
    $cand = Get-ChildItem '/usr/lib/postgresql/*/bin/psql' -ErrorAction SilentlyContinue |
        Sort-Object FullName -Descending | Select-Object -First 1
    if ($cand) { return $cand.FullName }
    return $null
}

function Get-Od19PathSeparator {
    <# ตัวคั่นในตัวแปร PATH/PYTHONPATH — Windows ';' · Linux/macOS ':' #>
    if ((Get-Od19Platform) -eq 'Windows') { return ';' }
    return ':'
}

function Get-Od19PwshCommand {
    <# คำสั่งเรียก PowerShell สำหรับ process ลูก — Windows: powershell (มีมาเสมอ) · Linux/macOS: pwsh #>
    if ((Get-Od19Platform) -eq 'Windows') { return 'powershell' }
    return 'pwsh'
}

function Sync-Od19Directory {
    <# mirror-sync โฟลเดอร์ $Source -> $Destination (ลบไฟล์ปลายทางที่ไม่มีในต้นทาง · ข้าม __pycache__/.git/*.pyc/*.pyo)
       Windows: robocopy /MIR · Linux/macOS: rsync -a --delete
       คืน 0 = สำเร็จ, ไม่ใช่ 0 = ผิดพลาด #>
    param(
        [Parameter(Mandatory)][string]$Source,
        [Parameter(Mandatory)][string]$Destination
    )
    if ((Get-Od19Platform) -eq 'Windows') {
        robocopy $Source $Destination /MIR /XD __pycache__ .git /XF *.pyc *.pyo /NP /R:1 /W:1 /NFL /NDL /NJH /NJS | Out-Null
        $rc = $LASTEXITCODE
        # robocopy: exit 0-7 = สำเร็จ · >=8 = ผิดพลาด
        if ($rc -ge 8) { return 1 }
        return 0
    }
    & rsync -a --delete --exclude '__pycache__' --exclude '.git' --exclude '*.pyc' --exclude '*.pyo' "$Source/" "$Destination/" | Out-Null
    return $LASTEXITCODE
}

function Add-Od19PgToolsToPath {
    <# เติม path ของ pg tools (pg_dump / psql / pg_restore) เข้า $env:PATH ให้ odoo.tools.find_pg_tool หาเจอ
       Windows: ค้นหา C:\Program Files\PostgreSQL\<ver>\bin · Linux: ใช้ของที่อยู่ใน PATH อยู่แล้ว (fallback: /usr/lib/postgresql/*/bin) #>
    if ((Get-Od19Platform) -eq 'Windows') {
        $pgRoot = Get-ChildItem 'C:\Program Files\PostgreSQL' -Directory -ErrorAction SilentlyContinue |
            Sort-Object Name -Descending | Select-Object -First 1
        if ($pgRoot) {
            $bin = Join-Path $pgRoot.FullName 'bin'
            if (Test-Path -LiteralPath (Join-Path $bin 'pg_dump.exe')) { $env:PATH = "$bin$env:PATH" }
        }
        return
    }
    if (Get-Command pg_dump -ErrorAction SilentlyContinue) { return }
    $cand = Get-ChildItem '/usr/lib/postgresql/*/bin/pg_dump' -ErrorAction SilentlyContinue |
        Sort-Object FullName -Descending | Select-Object -First 1
    if ($cand) { $env:PATH = "$(Split-Path $cand.FullName):$env:PATH" }
}

function Read-Od19Conf {
    <# อ่านไฟล์ odoo.conf -> hashtable (คีย์ = ชื่อ option) #>
    param([Parameter(Mandatory)][string]$Config)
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

function Test-Od19Administrator {
    <# Windows: สิทธิ์ Administrator · Linux/macOS: euid = 0 (root) #>
    if ((Get-Od19Platform) -eq 'Windows') {
        $id = [Security.Principal.WindowsIdentity]::GetCurrent()
        $pr = New-Object Security.Principal.WindowsPrincipal($id)
        return $pr.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
    }
    $uid = & id -u 2>$null
    return ($uid -eq '0')
}

# ==========================================================================
# กลุ่มพอร์ต / process
# ==========================================================================

function Test-Od19Port {
    <# ตรวจว่ามีพอร์ตที่ "มี process จริงเป็นเจ้าของ" ฟังอยู่หรือไม่
       Windows: Get-NetTCPConnection + fallback netstat (ครอบคลุม listener บน [::]) และตัด ghost PID 0
       Linux  : ss (ถ้ามี) ไม่งั้น lsof #>
    param([Parameter(Mandatory)][int]$Port)
    if ((Get-Od19Platform) -eq 'Windows') {
        $real = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue |
                Where-Object { $_.OwningProcess -and $_.OwningProcess -ne 0 }
        if ($real) { return $true }
        $hit = netstat -ano | Select-String -Pattern ":$Port\s" | Select-String -Pattern 'LISTENING' |
               Where-Object { $_ -notmatch 'LISTENING\s+0\s*$' }
        return [bool]$hit
    }
    if (Get-Command ss -ErrorAction SilentlyContinue) {
        $out = & ss -H -ltn "sport = :$Port" 2>$null
        return [bool]$out
    }
    $out = & lsof -nP -iTCP:$Port -sTCP:LISTEN 2>$null
    return [bool]$out
}

function Get-Od19PortHolders {
    <# คืน array ของ PID ที่จับพอร์ต (ทุก TCP state บน Windows · LISTEN บน Linux) #>
    param([Parameter(Mandatory)][int]$Port)
    if ((Get-Od19Platform) -eq 'Windows') {
        $pids = @()
        $pids += Get-NetTCPConnection -LocalPort $Port -ErrorAction SilentlyContinue |
                 Select-Object -ExpandProperty OwningProcess -Unique
        $pids += netstat -ano | Select-String -Pattern ":$Port\s" |
                 ForEach-Object { ($_.ToString().Trim() -split '\s+')[-1] }
        return @($pids | Where-Object { ($_ -as [int]) -and [int]$_ -gt 0 } | Sort-Object -Unique)
    }
    $pids = @()
    if (Get-Command ss -ErrorAction SilentlyContinue) {
        $out = & ss -ltnp "sport = :$Port" 2>$null
        foreach ($line in $out) {
            foreach ($m in [regex]::Matches([string]$line, 'pid=(\d+)')) { $pids += $m.Groups[1].Value }
        }
    }
    if ((-not $pids) -and (Get-Command lsof -ErrorAction SilentlyContinue)) {
        $pids += (& lsof -t -nP -iTCP:$Port -sTCP:LISTEN 2>$null)
    }
    return @($pids | Where-Object { $_ } | Sort-Object -Unique)
}

function Stop-Od19PortHolders {
    <# ปิดทุก process ที่ยังจับพอร์ตอยู่ในรายการ $Ports #>
    param([Parameter(Mandatory)][int[]]$Ports, [switch]$Quiet)
    $plat = Get-Od19Platform
    foreach ($port in ($Ports | Select-Object -Unique)) {
        foreach ($procId in (Get-Od19PortHolders -Port $port)) {
            if (-not $Quiet) { Write-Host "  kill process on port $port (PID $procId)" -ForegroundColor DarkYellow }
            if ($plat -eq 'Windows') { Stop-Process -Id ([int]$procId) -Force -ErrorAction SilentlyContinue }
            else { & kill -9 $procId 2>$null }
        }
    }
}

function Get-Od19OdooProcesses {
    <# คืน process odoo-bin ที่รันอยู่ (มีคุณสมบัติ ProcessId, CommandLine) #>
    param([Parameter(Mandatory)][string]$Root)
    if ((Get-Od19Platform) -eq 'Windows') {
        $venvDir = [regex]::Escape((Join-Path $Root 'venv19'))
        return @(Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object {
            $_.Name -eq 'python.exe' -and (
                ($_.CommandLine    -and $_.CommandLine    -match 'odoo-bin') -or
                ($_.ExecutablePath -and $_.ExecutablePath -match $venvDir)
            )
        })
    }
    $result = @()
    foreach ($line in (& ps -eo pid=,args= 2>$null)) {
        if ($line -match 'odoo-bin') {
            $trim = ([string]$line).Trim()
            $sp = $trim.IndexOf(' ')
            $pidVal = if ($sp -gt 0) { $trim.Substring(0, $sp) } else { $trim }
            $result += [pscustomobject]@{ ProcessId = [int]$pidVal; CommandLine = $trim }
        }
    }
    return $result
}

function Stop-Od19OdooProcesses {
    param([Parameter(Mandatory)][string]$Root, [switch]$Quiet)
    $plat = Get-Od19Platform
    foreach ($p in (Get-Od19OdooProcesses -Root $Root)) {
        if (-not $Quiet) { Write-Host "  kill Odoo process PID $($p.ProcessId)" -ForegroundColor DarkYellow }
        if ($plat -eq 'Windows') { Stop-Process -Id $p.ProcessId -Force -ErrorAction SilentlyContinue }
        else { & kill -9 $p.ProcessId 2>$null }
    }
}

function Get-Od19NginxProcesses {
    <# คืน process nginx (มีคุณสมบัติ Id, Name) #>
    if ((Get-Od19Platform) -eq 'Windows') { return @(Get-Process nginx -ErrorAction SilentlyContinue) }
    $res = @()
    foreach ($line in (& ps -eo pid=,comm= 2>$null)) {
        $t = ([string]$line).Trim(); $sp = $t.IndexOf(' ')
        if ($sp -gt 0) {
            $pidVal = $t.Substring(0, $sp); $comm = $t.Substring($sp + 1).Trim()
            if ($comm -match 'nginx') { $res += [pscustomobject]@{ Id = [int]$pidVal; Name = 'nginx' } }
        }
    }
    return $res
}

function Stop-Od19NginxProcesses {
    param([switch]$Quiet)
    $plat = Get-Od19Platform
    foreach ($p in (Get-Od19NginxProcesses)) {
        if (-not $Quiet) { Write-Host "  kill nginx process PID $($p.Id)" -ForegroundColor DarkYellow }
        if ($plat -eq 'Windows') { Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue }
        else { & kill -9 $p.Id 2>$null }
    }
}

function Get-Od19NginxStatus {
    <# คืน 'Running' | 'Stopped'
       Windows: ดูจาก process nginx · Linux: systemctl is-active nginx (fallback process) #>
    param([string]$Service = 'nginx')
    if ((Get-Od19Platform) -eq 'Windows') {
        if ((Get-Od19NginxProcesses).Count -gt 0) { return 'Running' } else { return 'Stopped' }
    }
    $active = & systemctl is-active $Service 2>$null
    switch ([string]$active) {
        'active'   { return 'Running' }
        'inactive' { return 'Stopped' }
        default {
            if ((Get-Od19NginxProcesses).Count -gt 0) { return 'Running' } else { return 'Stopped' }
        }
    }
}

function Start-Od19Nginx {
    <# Windows: เริ่ม nginx.exe จาก $NginxDir แบบ detached · Linux: systemctl start nginx #>
    param([string]$NginxDir)
    if ((Get-Od19Platform) -eq 'Windows') {
        $exe = Join-Path $NginxDir 'nginx.exe'
        if (-not (Test-Path -LiteralPath $exe)) { return $false }
        Start-Od19DetachedProcess -FilePath $exe -ArgumentList @() -WorkingDirectory $NginxDir
        return $true
    }
    & systemctl start nginx 2>$null
    return ($LASTEXITCODE -eq 0)
}

# ==========================================================================
# กลุ่ม PostgreSQL
# ==========================================================================

function Get-Od19PostgresStatus {
    <# คืน 'Running' | 'Stopped' | 'Unknown' #>
    param([string]$Service = 'postgresql')
    if ((Get-Od19Platform) -eq 'Windows') {
        $svc = Get-Service -Name $Service -ErrorAction SilentlyContinue
        if (-not $svc) { return 'Unknown' }
        return $svc.Status.ToString()
    }
    $active = & systemctl is-active $Service 2>$null
    switch ([string]$active) {
        'active'   { return 'Running' }
        'inactive' { return 'Stopped' }
        'failed'   { return 'Stopped' }
        default    { return 'Unknown' }
    }
}

function Start-Od19Postgres {
    param([string]$Service = 'postgresql')
    if ((Get-Od19Platform) -eq 'Windows') {
        Start-Service -Name $Service -ErrorAction SilentlyContinue
        return
    }
    & systemctl start $Service 2>$null
}

function Stop-Od19Postgres {
    param([string]$Service = 'postgresql')
    if ((Get-Od19Platform) -eq 'Windows') {
        Stop-Service -Name $Service -Force -ErrorAction SilentlyContinue
        return
    }
    & systemctl stop $Service 2>$null
}

function Get-Od19PostgresOtherServices {
    <# Windows: service 'postgresql*' อื่นที่ยังรันอยู่ (เช่น เวอร์ชัน 15 ของระบบเดิม) · Linux: คืน array ว่าง #>
    param([string]$KeepService = 'postgresql')
    if ((Get-Od19Platform) -ne 'Windows') { return @() }
    return @(Get-Service -Name 'postgresql*' -ErrorAction SilentlyContinue |
             Where-Object { $_.Name -ne $KeepService -and $_.Status -eq 'Running' })
}

# ==========================================================================
# กลุ่มอื่น ๆ
# ==========================================================================

function Start-Od19DetachedProcess {
    <# เริ่ม process แบบ detached (ไม่ตายเมื่อปิดหน้าต่าง terminal)
       Windows: Win32_Process.Create · Linux: setsid (แยก session) #>
    param(
        [Parameter(Mandatory)][string]$FilePath,
        [string[]]$ArgumentList = @(),
        [string]$WorkingDirectory
    )
    if ((Get-Od19Platform) -eq 'Windows') {
        $cmd = '"' + $FilePath + '"'
        if ($ArgumentList.Count) { $cmd += ' ' + (($ArgumentList | ForEach-Object { '"' + $_ + '"' }) -join ' ') }
        Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{
            CommandLine      = $cmd
            CurrentDirectory = $WorkingDirectory
        } | Out-Null
        return
    }
    $argStr = ($ArgumentList | ForEach-Object { if ($_ -match '\s') { '"' + $_ + '"' } else { $_ } }) -join ' '
    & bash -c "cd '$WorkingDirectory' && setsid '$FilePath' $argStr > /dev/null 2>&1 < /dev/null &" | Out-Null
}

function Test-Od19Http {
    <# ตรวจว่า URL ตอบ HTTP 200 ภายในเวลา $TimeoutSec (ใช้ได้ทั้ง Windows และ Linux) #>
    param([Parameter(Mandatory)][string]$Url, [int]$TimeoutSec = 5)
    try {
        return ((Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec $TimeoutSec).StatusCode -eq 200)
    } catch {
        return $false
    }
}
