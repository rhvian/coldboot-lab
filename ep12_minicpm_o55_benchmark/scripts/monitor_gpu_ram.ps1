$Host.UI.RawUI.WindowTitle = "EP12 RTX 2080 Ti 22GB Live Monitor"
while ($true) {
    Clear-Host
    Write-Output ("=== RTX 2080 Ti 22GB & RAM Live Monitor | " + (Get-Date -Format "HH:mm:ss") + " ===")
    Write-Output ""
    nvidia-smi --query-gpu=name,temperature.gpu,power.draw,memory.used,memory.total,utilization.gpu --format=csv
    Write-Output ""
    $os = Get-CimInstance Win32_OperatingSystem
    $tot = [math]::Round($os.TotalVisibleMemorySize / 1MB, 2)
    $free = [math]::Round($os.FreePhysicalMemory / 1MB, 2)
    $used = [math]::Round($tot - $free, 2)
    Write-Output ("Host RAM: Used = {0:N2} GB / {1:N2} GB  (Free = {2:N2} GB)" -f $used, $tot, $free)
    Start-Sleep -Seconds 2
}
