param(
    [int]$TimeoutSec = 45
)

$ErrorActionPreference = "Stop"
$javaHome = "C:\Users\Markesr\.jdks\temurin-25\jdk-25.0.5.1+2"
$env:JAVA_HOME = $javaHome
$env:PATH = "$javaHome\bin;$env:PATH"

$root = Split-Path -Parent $PSScriptRoot
$runDir = Join-Path $root "versions\26.4.1-fabric\run"
New-Item -ItemType Directory -Force -Path $runDir | Out-Null

$psi = New-Object System.Diagnostics.ProcessStartInfo
$psi.FileName = Join-Path $root "gradlew.bat"
$psi.Arguments = ":26.4.1-fabric:runClient --no-daemon"
$psi.WorkingDirectory = $root
$psi.UseShellExecute = $false
$psi.RedirectStandardOutput = $true
$psi.RedirectStandardError = $true
$psi.CreateNoWindow = $true

$proc = New-Object System.Diagnostics.Process
$proc.StartInfo = $psi

$outputBuilder = New-Object System.Text.StringBuilder
$outHandler = {
    if ($null -ne $EventArgs.Data) {
        [void]$Event.MessageData.AppendLine($EventArgs.Data)
    }
}
$outEvent = Register-ObjectEvent -InputObject $proc -EventName OutputDataReceived -Action $outHandler -MessageData $outputBuilder
$errEvent = Register-ObjectEvent -InputObject $proc -EventName ErrorDataReceived -Action $outHandler -MessageData $outputBuilder

Write-Host "=== STARTING 26.4.1-fabric CLIENT SMOKE TEST ==="
[void]$proc.Start()
$proc.BeginOutputReadLine()
$proc.BeginErrorReadLine()

$sw = [System.Diagnostics.Stopwatch]::StartNew()
$ready = $false
while (-not $proc.HasExited -and $sw.Elapsed.TotalSeconds -lt $TimeoutSec) {
    Start-Sleep -Milliseconds 500
    $text = $outputBuilder.ToString()
    if ($text -match "OpenAL initialized|Created: 2048|Created: 1024|Created: 512|Sound engine started|Unable to initialize GLFW|GLFW error") {
        $ready = $true
        Start-Sleep -Seconds 2
        break
    }
}

if (-not $proc.HasExited) {
    & taskkill /T /F /PID $proc.Id | Out-Null
}
$proc.WaitForExit(10000) | Out-Null
Unregister-Event -SourceIdentifier $outEvent.Name -ErrorAction SilentlyContinue
Unregister-Event -SourceIdentifier $errEvent.Name -ErrorAction SilentlyContinue

$fullLog = $outputBuilder.ToString()
Set-Content -Path (Join-Path $runDir "smoke_client_stdout.log") -Value $fullLog -Encoding UTF8

Write-Host "Duration=$([math]::Round($sw.Elapsed.TotalSeconds, 1))s  ReadySignal=$ready"
$hits = ($fullLog -split "`r?`n") | Where-Object {
    $_ -match "shieldslide|ShieldSlide|sounds\.json|missing sound|GLFW|OpenAL|Created:|ERROR|Exception"
}
$hits | Select-Object -First 35 | ForEach-Object { Write-Host "  $_" }
