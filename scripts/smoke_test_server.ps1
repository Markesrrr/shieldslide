param(
    [Parameter(Mandatory = $true)][string]$Target,
    [int]$TimeoutSec = 120
)

$ErrorActionPreference = "Stop"
$javaHome = "C:\Users\Markesr\.jdks\temurin-25\jdk-25.0.5.1+2"
$env:JAVA_HOME = $javaHome
$env:PATH = "$javaHome\bin;$env:PATH"

$root = Split-Path -Parent $PSScriptRoot
$runDir = Join-Path $root "versions\$Target\run"
New-Item -ItemType Directory -Force -Path $runDir | Out-Null
Set-Content -Path (Join-Path $runDir "eula.txt") -Value "eula=true" -Encoding ASCII

$logFile = Join-Path $runDir "smoke_stdout.log"
if (Test-Path $logFile) { Remove-Item $logFile -Force }

$psi = New-Object System.Diagnostics.ProcessStartInfo
$psi.FileName = Join-Path $root "gradlew.bat"
$psi.Arguments = ":${Target}:runServer --no-daemon"
$psi.WorkingDirectory = $root
$psi.UseShellExecute = $false
$psi.RedirectStandardInput = $true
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

Write-Host "=== STARTING $Target ==="
[void]$proc.Start()
$proc.BeginOutputReadLine()
$proc.BeginErrorReadLine()

$sw = [System.Diagnostics.Stopwatch]::StartNew()
$sentStop = $false
while (-not $proc.HasExited -and $sw.Elapsed.TotalSeconds -lt $TimeoutSec) {
    Start-Sleep -Milliseconds 500
    $text = $outputBuilder.ToString()
    if (-not $sentStop -and $text -match "Done \(") {
        Write-Host "[$Target] Server reached Done ( in $([math]::Round($sw.Elapsed.TotalSeconds, 1))s, sending stop..."
        $proc.StandardInput.WriteLine("stop")
        $proc.StandardInput.Flush()
        $sentStop = $true
        $stopDeadline = $sw.Elapsed.TotalSeconds + 8.0
    }
    if ($sentStop -and $sw.Elapsed.TotalSeconds -ge $stopDeadline) {
        Write-Host "[$Target] Clean stop grace elapsed, terminating process tree..."
        & taskkill /T /F /PID $proc.Id | Out-Null
        break
    }
}

if (-not $proc.HasExited) {
    Write-Host "[$Target] TIMEOUT after ${TimeoutSec}s, killing process tree..."
    & taskkill /T /F /PID $proc.Id | Out-Null
}

$proc.WaitForExit(10000) | Out-Null
Unregister-Event -SourceIdentifier $outEvent.Name -ErrorAction SilentlyContinue
Unregister-Event -SourceIdentifier $errEvent.Name -ErrorAction SilentlyContinue

$fullLog = $outputBuilder.ToString()
Set-Content -Path $logFile -Value $fullLog -Encoding UTF8

$initHits = ($fullLog -split "`r?`n") | Where-Object { $_ -match "ShieldSlide initialized" }
$errHits = ($fullLog -split "`r?`n") | Where-Object {
    ($_ -match "\bERROR\b" -or $_ -match "Exception" -or $_ -match "Couldn't parse data file" -or $_ -match "Failed to load") -and
    ($_ -match "shieldslide" -or $_ -match "wax_shield" -or $_ -match "Recipe" -or $_ -match "Tag" -or $_ -match "ERROR")
}

Write-Host "[$Target] ExitCode=$($proc.ExitCode)  Done=$sentStop  Duration=$([math]::Round($sw.Elapsed.TotalSeconds, 1))s"
if ($initHits) { Write-Host "[$Target] Init: $(($initHits | Select-Object -First 1))" } else { Write-Host "[$Target] WARNING: ShieldSlide init line not seen!" }
if ($errHits) {
    Write-Host "[$Target] ERRORS/WARNINGS:"
    $errHits | Select-Object -First 20 | ForEach-Object { Write-Host "  $_" }
} else {
    Write-Host "[$Target] ZERO errors detected!"
}
if (-not $sentStop) { exit 1 }
exit 0
