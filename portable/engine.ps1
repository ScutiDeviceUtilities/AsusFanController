# Starts or stops the fan engine of the portable version. The driver needs SYSTEM, so a scheduled task without a
# trigger starts it: nothing runs again after a restart of Windows.
param([switch]$Start, [switch]$Stop, [switch]$Elevated)

$ErrorActionPreference = "Stop"
$Task = "AsusFanEnginePortable"
$Engine = Join-Path $PSScriptRoot "AsusFanEngine.exe"
$Icacls = "$env:SystemRoot\System32\icacls.exe"

function Assert-NoOtherFanProgram {
    if (Get-Process AsusFanControlUI -ErrorAction SilentlyContinue) {
        throw "The old ASUS Fan Controller is running. Right-click its tray icon, choose Quit, then start this again."
    }
    if (Get-ScheduledTask -TaskName AsusFanEngine -ErrorAction SilentlyContinue) {
        throw "ASUS Fan Controller is installed on this PC. Use the installed one, or uninstall it first."
    }
}

function Invoke-Icacls {
    & $Icacls @args | Out-Null
    if ($LASTEXITCODE) { throw "The settings folder could not be protected, so the fan engine was not started." }
}

function Test-Link($Item) { $Item.Attributes -band [IO.FileAttributes]::ReparsePoint }

# SYSTEM writes here, so normal users may only read. The same rights as in installer.iss.
function Protect-DataFolder {
    $folder = Join-Path $env:ProgramData "AsusFanControlUI"
    if ((Test-Path -LiteralPath $folder) -and (Test-Link (Get-Item -LiteralPath $folder -Force))) {
        (Get-Item -LiteralPath $folder -Force).Delete()  # the link only, not what it points to
    }
    New-Item -ItemType Directory -Force -Path $folder | Out-Null
    Invoke-Icacls $folder /setowner "*S-1-5-32-544" /T /L /Q
    Invoke-Icacls $folder /inheritance:r /grant:r "*S-1-5-18:(OI)(CI)F" "*S-1-5-32-544:(OI)(CI)F" "*S-1-5-32-545:(OI)(CI)RX" /Q
    foreach ($item in Get-ChildItem -LiteralPath $folder -Force) {
        if (Test-Link $item) { $item.Delete() } else { Invoke-Icacls $item.FullName /reset /T /L /Q }
    }
}

function Start-Engine {
    Assert-NoOtherFanProgram
    Protect-DataFolder
    $action = New-ScheduledTaskAction -Execute "`"$Engine`""
    $principal = New-ScheduledTaskPrincipal -UserId "S-1-5-18" -LogonType ServiceAccount -RunLevel Highest
    $settings = New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -AllowStartIfOnBatteries `
        -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::Zero) -Priority 4
    Register-ScheduledTask -TaskName $Task -Action $action -Principal $principal -Settings $settings `
        -Description "Runs the portable ASUS Fan Controller engine when Start.bat asks for it." -Force | Out-Null
    Start-ScheduledTask -TaskName $Task
}

function Stop-Engine {
    if (Get-ScheduledTask -TaskName AsusFanEngine -ErrorAction SilentlyContinue) {
        throw "ASUS Fan Controller is installed on this PC. Its engine is not stopped from here."
    }
    # Never by force: only a normal stop gives the fans back.
    $process = Start-Process -FilePath $Engine -ArgumentList "--stop" -Wait -PassThru
    if ($process.ExitCode) { throw "The fan engine did not stop. Restart Windows to give the fans back." }
    if (Get-ScheduledTask -TaskName $Task -ErrorAction SilentlyContinue) {
        Unregister-ScheduledTask -TaskName $Task -Confirm:$false
    }
}

try {
    if ($Start -eq $Stop) { throw "Use Start.bat or 'Stop fan engine.bat'." }
    if (-not $Elevated) {
        if ($Start) { Assert-NoOtherFanProgram }
        $verb = if ($Start) { "-Start" } else { "-Stop" }
        $arguments = "-NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`" $verb -Elevated"
        $process = Start-Process powershell -Verb RunAs -WindowStyle Hidden -ArgumentList $arguments -Wait -PassThru
        exit $process.ExitCode
    }
    if ($Start) { Start-Engine } else { Stop-Engine }
} catch {
    Add-Type -AssemblyName System.Windows.Forms
    [void][Windows.Forms.MessageBox]::Show($_.Exception.Message, "ASUS Fan Controller", "OK", "Warning")
    exit 1
}
