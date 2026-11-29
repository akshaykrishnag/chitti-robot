# Read-only Pi source transfer. Run from Windows PowerShell in the Robot folder.
# The script reads remote source files; it never starts programs on the robot.
param([string]$Pi = 'chitti@192.168.0.119')

$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$destination = Join-Path $root 'raspberry_pi\checkpoint_step31'
$scp = Join-Path $env:WINDIR 'System32\OpenSSH\scp.exe'
if (-not (Test-Path -LiteralPath $scp)) { throw "OpenSSH scp.exe not found at $scp" }

function Copy-PiPythonDirectory {
    param([string]$RemoteDirectory, [string]$LocalSubdirectory)
    $target = Join-Path $destination $LocalSubdirectory
    New-Item -ItemType Directory -Force -Path $target | Out-Null
    Write-Host "Copying Python sources from $RemoteDirectory"
    & $scp -p "${Pi}:${RemoteDirectory}/*.py" $target
    if ($LASTEXITCODE -ne 0) { Write-Warning "Could not copy Python sources from $RemoteDirectory." }
}

# Copy the ROS source package, including its resource and tests. No build/install/log folders.
$rosTarget = Join-Path $destination 'chitti_driver'
New-Item -ItemType Directory -Force -Path $rosTarget | Out-Null
Write-Host 'Copying ROS chitti_driver source package'
& $scp -rp "${Pi}:/home/chitti/chitti_ws/src/chitti_driver/." $rosTarget
if ($LASTEXITCODE -ne 0) { Write-Warning 'Could not copy chitti_driver.' }

Copy-PiPythonDirectory '/home/chitti/chitti_hailo' 'hailo'
Copy-PiPythonDirectory '/home/chitti/chitti_vlm' 'assistant'
Copy-PiPythonDirectory '/home/chitti/chitti_sensors' 'sensors'
Copy-PiPythonDirectory '/home/chitti/chitti_autonomy' 'autonomy'

Write-Host "Done. Copied sources are under $destination"
Write-Host 'Each folder uses one SCP connection. Check the copied file list before committing.'
