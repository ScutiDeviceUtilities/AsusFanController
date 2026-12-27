; Inno Setup script. Compile after PyInstaller: ISCC installer.iss  ->  dist\AsusFanController-Setup.exe
#ifndef ExeDir
  #define ExeDir "dist"
#endif
#define ExeName "AsusFanControlUI.exe"
#define TaskName "_ZAsusFanController"

[Setup]
AppName=ASUS Fan Controller
AppVersion=1.2.0
DefaultDirName={autopf}\AsusFanController
DisableProgramGroupPage=yes
PrivilegesRequired=admin
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=dist
OutputBaseFilename=AsusFanController-Setup
Compression=lzma
SolidCompression=yes
; The app runs as SYSTEM and must be quit from its tray, see WaitForAppToQuit.
CloseApplications=no
UninstallDisplayIcon={app}\{#ExeName}
SetupIconFile=src\asusfancontrol\assets\fan.ico

[Tasks]
Name: "startup"; Description: "Start with Windows"
Name: "desktopicon"; Description: "Create a desktop shortcut"

[Files]
Source: "{#ExeDir}\{#ExeName}"; DestDir: "{app}"; Flags: ignoreversion
Source: "THIRD_PARTY_NOTICES.txt"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\ASUS Fan Controller"; Filename: "{app}\{#ExeName}"
Name: "{autodesktop}\ASUS Fan Controller"; Filename: "{app}\{#ExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#ExeName}"; Description: "Launch ASUS Fan Controller"; Flags: nowait postinstall skipifsilent runascurrentuser

[Code]
function RunPowerShell(const Script: String): Boolean;
var
  ExitCode: Integer;
begin
  Result := Exec(ExpandConstant('{sys}\WindowsPowerShell\v1.0\powershell.exe'),
    '-NoProfile -NonInteractive -Command "$ErrorActionPreference = ''Stop''; ' + Script + '"',
    '', SW_HIDE, ewWaitUntilTerminated, ExitCode) and (ExitCode = 0);
end;

function AppIsRunning: Boolean;
var
  ExitCode: Integer;
begin
  Result := Exec(ExpandConstant('{cmd}'),
    ExpandConstant('/C {sys}\tasklist.exe /FI "IMAGENAME eq {#ExeName}" | {sys}\find.exe /I "{#ExeName}"'),
    '', SW_HIDE, ewWaitUntilTerminated, ExitCode) and (ExitCode = 0);
end;

{ Never force-close: only a normal quit hands the fans back to the motherboard. }
function WaitForAppToQuit: Boolean;
begin
  Result := True;
  while Result and AppIsRunning do
    Result := SuppressibleMsgBox('ASUS Fan Controller is running.' + #13#10 +
      'Right-click its tray icon, choose Quit, then press OK.',
      mbInformation, MB_OKCANCEL, IDCANCEL) = IDOK;
end;

function InitializeSetup: Boolean;
begin
  Result := WaitForAppToQuit;
end;

function InitializeUninstall: Boolean;
begin
  Result := WaitForAppToQuit;
end;

{ Same task as autostart.py register(). }
procedure CurStepChanged(CurStep: TSetupStep);
var
  Exe: String;
begin
  if (CurStep <> ssPostInstall) or not WizardIsTaskSelected('startup') then
    exit;
  Exe := ExpandConstant('{app}\{#ExeName}');
  StringChangeEx(Exe, '''', '''''', True);
  if not RunPowerShell(
    '$UserName = (Get-CimInstance -ClassName Win32_ComputerSystem).UserName; ' +
    '$Action = New-ScheduledTaskAction -Execute ''' + Exe + '''; ' +
    '$Trigger = New-ScheduledTaskTrigger -AtLogOn; ' +
    '$Principal = New-ScheduledTaskPrincipal -UserId $UserName -RunLevel Highest; ' +
    'Register-ScheduledTask -TaskName ''{#TaskName}'' -Action $Action -Trigger $Trigger -Principal $Principal ' +
    '-Description ''Launches ASUS Fan Controller, already elevated, at logon.'' -Force | Out-Null') then
    SuppressibleMsgBox('Could not register the startup task. Turn on "Start with Windows" in the app''s Settings.',
      mbError, MB_OK, IDOK);
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usUninstall then
    RunPowerShell('Unregister-ScheduledTask -TaskName ''{#TaskName}'' -Confirm:$false -ErrorAction SilentlyContinue');
end;
