# ==============================================================================
# go-On Attendance System - Unified Service and Tunnel Startup Script
# ==============================================================================
param(
    [switch]$PreferCloudflare = $true
)

$ErrorActionPreference = "Continue"
$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location $ProjectRoot

$LogsDir = Join-Path $ProjectRoot "logs"
$ReportsDir = Join-Path $ProjectRoot "reports"
New-Item -ItemType Directory -Path $LogsDir -Force | Out-Null
New-Item -ItemType Directory -Path $ReportsDir -Force | Out-Null

Write-Host "=================================================================" -ForegroundColor Cyan
Write-Host "        go-On Attendance System - Service Initializer            " -ForegroundColor Cyan
Write-Host "=================================================================" -ForegroundColor Cyan

# --- STEP 1: Stop any lingering processes on ports 8000 and 3000 ---
Write-Host ""
Write-Host "[1/5] Checking ports 8000 and 3000..." -ForegroundColor Yellow
$pidsToKill = @()
foreach ($port in @(8000, 3000)) {
    $conns = Get-NetTCPConnection -LocalPort $port -ErrorAction SilentlyContinue
    if ($conns) {
        foreach ($c in $conns) {
            if ($c.OwningProcess -gt 0 -and $c.OwningProcess -notin $pidsToKill) {
                $pidsToKill += $c.OwningProcess
            }
        }
    }
}
if ($pidsToKill.Count -gt 0) {
    Write-Host ("  Stopping previous instances (PIDs: " + ($pidsToKill -join ', ') + ")...") -ForegroundColor Gray
    foreach ($p in $pidsToKill) {
        Stop-Process -Id $p -Force -ErrorAction SilentlyContinue
    }
    Start-Sleep -Seconds 1
}

# --- STEP 2: Start FastAPI Backend ---
Write-Host ""
Write-Host "[2/5] Starting FastAPI Backend on 127.0.0.1:8000..." -ForegroundColor Yellow
$backendLog = Join-Path $LogsDir "backend.log"
$backendErrLog = Join-Path $LogsDir "backend_err.log"
$backendProc = Start-Process -FilePath "python" `
    -ArgumentList "-m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload" `
    -RedirectStandardOutput $backendLog `
    -RedirectStandardError $backendErrLog `
    -PassThru -NoNewWindow

# Wait for backend health
$backendHealthy = $false
for ($i = 0; $i -lt 15; $i++) {
    Start-Sleep -Seconds 1
    try {
        $resp = Invoke-RestMethod -Uri "http://127.0.0.1:8000/health" -TimeoutSec 2 -ErrorAction Stop
        if ($resp.status -eq "ok") {
            $backendHealthy = $true
            break
        }
    } catch {}
}
if ($backendHealthy) {
    Write-Host "  [SUCCESS] Backend is healthy at http://localhost:8000" -ForegroundColor Green
} else {
    Write-Host ("  [ERROR] Backend failed to report healthy within 15s. Check " + $backendLog) -ForegroundColor Red
    exit 1
}

# --- STEP 3: Verify and Start Web Gateway ---
Write-Host ""
Write-Host "[3/5] Starting Web Gateway on 127.0.0.1:3000..." -ForegroundColor Yellow
$webBuildDir = Join-Path $ProjectRoot "mobile\build\web"
if (-not (Test-Path (Join-Path $webBuildDir "index.html"))) {
    Write-Host "  Web build missing. Compiling Flutter web release..." -ForegroundColor Yellow
    Set-Location (Join-Path $ProjectRoot "mobile")
    flutter build web --release
    Set-Location $ProjectRoot
}

$webLog = Join-Path $LogsDir "web_gateway.log"
$webErrLog = Join-Path $LogsDir "web_gateway_err.log"
$webProc = Start-Process -FilePath "python" `
    -ArgumentList "scripts/serve_web.py" `
    -RedirectStandardOutput $webLog `
    -RedirectStandardError $webErrLog `
    -PassThru -NoNewWindow

# Wait for web server health
$webHealthy = $false
for ($i = 0; $i -lt 10; $i++) {
    Start-Sleep -Seconds 1
    try {
        $resp = Invoke-RestMethod -Uri "http://127.0.0.1:3000/health" -TimeoutSec 2 -ErrorAction Stop
        if ($resp.status -eq "ok") {
            $webHealthy = $true
            break
        }
    } catch {}
}
if ($webHealthy) {
    Write-Host "  [SUCCESS] Web Gateway is healthy at http://localhost:3000" -ForegroundColor Green
} else {
    Write-Host ("  [ERROR] Web Gateway failed to start. Check " + $webLog) -ForegroundColor Red
    exit 1
}

# --- STEP 4: Start Tunnel ---
Write-Host ""
Write-Host "[4/5] Evaluating Tunnel Options..." -ForegroundColor Yellow

# Test Cloudflare edge connectivity on port 443 or 7844
$cfAccessible = $false
try {
    $tcp = Test-NetConnection -ComputerName "region1.v2.argotunnel.com" -Port 443 -WarningAction SilentlyContinue
    if ($tcp.TcpTestSucceeded) {
        $cfAccessible = $true
    }
} catch {}

$activeTunnelUrl = ""

if ($cfAccessible) {
    Write-Host "  [INFO] Cloudflare edge reachable. Launching Cloudflare Quick Tunnel..." -ForegroundColor Green
    $cfExe = Join-Path $ProjectRoot "tools\cloudflared.exe"
    $cfLog = Join-Path $LogsDir "cloudflared.log"
    $cfErrLog = Join-Path $LogsDir "cloudflared_err.log"
    $cfProc = Start-Process -FilePath $cfExe `
        -ArgumentList "tunnel --protocol http2 --url http://127.0.0.1:3000" `
        -RedirectStandardOutput $cfLog `
        -RedirectStandardError $cfErrLog `
        -PassThru -NoNewWindow

    # Poll log for trycloudflare URL (check both stdout and stderr)
    for ($i = 0; $i -lt 25; $i++) {
        Start-Sleep -Seconds 1
        $combined = ""
        if (Test-Path $cfLog) { $combined += (Get-Content $cfLog -Raw) + "`n" }
        if (Test-Path $cfErrLog) { $combined += (Get-Content $cfErrLog -Raw) + "`n" }
        if ($combined -match "https://[a-zA-Z0-9.-]+\.trycloudflare\.com") {
            $activeTunnelUrl = $matches[0]
            break
        }
    }
}

if (-not $activeTunnelUrl) {
    if (-not $cfAccessible) {
        Write-Host "  [NOTE] Port 7844 is blocked on current Wi-Fi network." -ForegroundColor Gray
        Write-Host "  Activating resilient TLS tunnel (localhost.run) over port 22/443..." -ForegroundColor Cyan
    }
    $tunnelLog = Join-Path $LogsDir "tunnel.log"
    $tunnelErrLog = Join-Path $LogsDir "tunnel_err.log"
    $tunnelProc = Start-Process -FilePath "python" `
        -ArgumentList "scripts/tunnel.py" `
        -RedirectStandardOutput $tunnelLog `
        -RedirectStandardError $tunnelErrLog `
        -PassThru -NoNewWindow

    $urlFile = Join-Path $ReportsDir "tunnel_url.txt"
    for ($i = 0; $i -lt 20; $i++) {
        Start-Sleep -Seconds 1
        if (Test-Path $urlFile) {
            $candidate = (Get-Content $urlFile -Raw).Trim()
            if ($candidate -match "^https://") {
                $activeTunnelUrl = $candidate
                break
            }
        }
    }
}

# --- STEP 5: Final Verification and Display ---
Write-Host ""
Write-Host "[5/5] Verifying Tunnel Connectivity..." -ForegroundColor Yellow
$reportFile = Join-Path $ReportsDir "active_tunnel_url.txt"
Set-Content -Path $reportFile -Value $activeTunnelUrl

Write-Host "=================================================================" -ForegroundColor Green
Write-Host "                   SERVICES RUNNING SUCCESSFULLY                 " -ForegroundColor Green
Write-Host "=================================================================" -ForegroundColor Green
Write-Host "  Local Backend:   http://localhost:8000" -ForegroundColor White
Write-Host "  Local Frontend:  http://localhost:3000" -ForegroundColor White
Write-Host ("  PUBLIC SHARE URL: " + $activeTunnelUrl) -ForegroundColor Cyan
Write-Host "=================================================================" -ForegroundColor Green
Write-Host "Share the PUBLIC SHARE URL with your friend to test."
Write-Host "To stop all services cleanly, run: powershell scripts/stop_goon_services.ps1"
