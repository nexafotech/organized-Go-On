# ==============================================================================
# go-On Attendance System - Unified Service and Tunnel Shutdown Script
# ==============================================================================

Write-Host "Stopping all go-On local services and tunnels..." -ForegroundColor Yellow

# Kill processes by listening ports
foreach ($port in @(8000, 3000)) {
    $conns = Get-NetTCPConnection -LocalPort $port -ErrorAction SilentlyContinue
    if ($conns) {
        foreach ($c in $conns) {
            if ($c.OwningProcess -gt 0) {
                Write-Host "  Stopping PID $($c.OwningProcess) on port $port..." -ForegroundColor Gray
                Stop-Process -Id $c.OwningProcess -Force -ErrorAction SilentlyContinue
            }
        }
    }
}

$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$ProjectPattern = [regex]::Escape($ProjectRoot)

# Kill go-On specific cloudflared if running
Get-CimInstance Win32_Process -Filter "Name = 'cloudflared.exe'" -ErrorAction SilentlyContinue | ForEach-Object {
    if ($_.CommandLine -match "3000" -or $_.CommandLine -match "8000" -or $_.ExecutablePath -match $ProjectPattern) {
        Write-Host "  Stopping go-On cloudflared process (PID $($_.ProcessId))..." -ForegroundColor Gray
        Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue
    }
}

# Kill go-On specific ssh if running for localhost.run tunnel
Get-CimInstance Win32_Process -Filter "Name = 'ssh.exe'" -ErrorAction SilentlyContinue | ForEach-Object {
    if ($_.CommandLine -match "localhost.run" -or $_.CommandLine -match "3000") {
        Write-Host "  Stopping go-On tunnel SSH process (PID $($_.ProcessId))..." -ForegroundColor Gray
        Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue
    }
}

Write-Host "`nAll go-On services have been stopped cleanly." -ForegroundColor Green
