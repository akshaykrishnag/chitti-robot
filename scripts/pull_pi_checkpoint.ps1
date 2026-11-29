# Read-only Pi source transfer. Run from Windows PowerShell in the Robot folder.
# The script reads remote source files; it never starts programs on the robot.
param([string]$Pi = 'chitti@192.168.0.119')

$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$destination = Join-Path $root 'raspberry_pi\checkpoint_step31'
$scp = Join-Path $env:WINDIR 'System32\OpenSSH\scp.exe'
if (-not (Test-Path -LiteralPath $scp)) { throw "OpenSSH scp.exe not found at $scp" }

function Copy-PiFiles {
    param([string]$RemoteDirectory, [string]$LocalSubdirectory, [string[]]$Files)
    $target = Join-Path $destination $LocalSubdirectory
    New-Item -ItemType Directory -Force -Path $target | Out-Null
    foreach ($file in $Files) {
        Write-Host "Copying $RemoteDirectory/$file"
        & $scp -p "${Pi}:${RemoteDirectory}/${file}" $target
        if ($LASTEXITCODE -ne 0) { Write-Warning "Could not copy $RemoteDirectory/$file (missing file or authentication error)." }
    }
}

# Copy the ROS source package, including its resource and tests. No build/install/log folders.
$rosTarget = Join-Path $destination 'chitti_driver'
New-Item -ItemType Directory -Force -Path $rosTarget | Out-Null
Write-Host 'Copying ROS chitti_driver source package'
& $scp -rp "${Pi}:/home/chitti/chitti_ws/src/chitti_driver/." $rosTarget
if ($LASTEXITCODE -ne 0) { Write-Warning 'Could not copy chitti_driver.' }

Copy-PiFiles '/home/chitti/chitti_hailo' 'hailo' @(
    'hailo_detection.py', 'hailo_detection_ros.py', 'hailo_tracking.py',
    'hailo_perception.py', 'perception_bridge.py'
)
Copy-PiFiles '/home/chitti/chitti_vlm' 'assistant' @(
    'gemini_assistant.py', 'chitti_assistant.py', 'chitti_voice.py',
    'chitti_smart_assistant.py'
)
Copy-PiFiles '/home/chitti/chitti_sensors' 'sensors' @(
    'ultrasonic_test.py', 'pico_motor_backup.py', 'pico_motor_sensor.py'
)
Copy-PiFiles '/home/chitti/chitti_autonomy' 'autonomy' @(
    'task_planner.py', 'task_executor.py', 'bench_motion.py'
)

Write-Host "Done. Copied sources are under $destination"
Write-Host 'A warning for a missing planned file is expected; tell Codex which warnings appeared.'
