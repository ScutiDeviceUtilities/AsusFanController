; Inno Setup script. Compile after PyInstaller: ISCC installer.iss  ->  dist\AsusFanController-Setup.exe
; The engine runs as SYSTEM and holds the fans, so it is never killed: `--stop` hands the fans back first.
#define AppExe "AsusFanController.exe"
#define EngineExe "AsusFanEngine.exe"
#define EngineTask "AsusFanEngine"
#define AppFolder "AsusFanController"
; The old app: one program that did everything, started by its own task.
#define OldExe "AsusFanControlUI.exe"
#define OldTask "_ZAsusFanController"

[Setup]
; Never change AppId: Setup finds an installed copy by it.
AppId=ASUS Fan Controller
AppName=ASUS Fan Controller
AppVersion=0.1.11
DefaultDirName={autopf}\{#AppFolder}
; Asked at the first install and when the app is moved. installer_engine.iss refuses a folder that normal users can change.
DisableDirPage=no
DisableProgramGroupPage=yes
PrivilegesRequired=admin
; Windows 10 1809, the oldest that Qt 6 supports.
MinVersion=10.0.17763
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=dist
OutputBaseFilename=AsusFanController-Setup
Compression=lzma
SolidCompression=yes
; Windows must not close the engine by force, see PrepareToInstall.
CloseApplications=no
UninstallDisplayIcon={app}\{#AppExe}
SetupIconFile=src\asusfancontrol\assets\fan.ico

#include "installer_existing.iss"
#include "installer_engine.iss"

[Tasks]
Name: "startup"; Description: "Start the app with Windows for my account, in the tray (the fan engine always starts)"
Name: "desktopicon"; Description: "Create a desktop shortcut"

[InstallDelete]
; Files of an older version would stay beside the new ones.
Type: files; Name: "{app}\{#OldExe}"
Type: filesandordirs; Name: "{app}\_internal"
; One that is not wanted any more would point to the old folder.
Type: files; Name: "{code:ShortcutFolder|desktop}\ASUS Fan Controller.lnk"; Check: IsMoving

[Dirs]
; Setup makes this folder itself, so the uninstaller has to be told to remove it.
Name: "{app}"; Flags: uninsalwaysuninstall

[Files]
Source: "dist\AsusFanController\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
Source: "THIRD_PARTY_NOTICES.txt"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{code:ShortcutFolder|programs}\ASUS Fan Controller"; Filename: "{app}\{#AppExe}"; Check: ShortcutsFit
Name: "{code:ShortcutFolder|desktop}\ASUS Fan Controller"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon; Check: ShortcutsFit

[Run]
; As the user who started Setup, so the Run key and the window belong to that account.
Filename: "{app}\{#AppExe}"; Parameters: "--enable-autostart"; Flags: runasoriginaluser waituntilterminated; Tasks: startup
Filename: "{app}\{#AppExe}"; Description: "Launch ASUS Fan Controller"; Flags: nowait postinstall skipifsilent runasoriginaluser

[UninstallDelete]
; Holds AsusWinIO64.dll, which the engine copied in.
Type: filesandordirs; Name: "{app}\_internal"

[Code]
var
  EngineHeld: Boolean;  { the task is off and has to come back when Setup does not finish }

function OldAppIsRunning: Boolean;
begin
  Result := RunHidden(ExpandConstant('{cmd}'),
    ExpandConstant('/C {sys}\tasklist.exe /FI "IMAGENAME eq {#OldExe}" | {sys}\find.exe /I "{#OldExe}"'));
end;

{ Never force-close: only a normal quit hands the fans back to the motherboard. }
function WaitForOldAppToQuit: Boolean;
begin
  Result := True;
  while Result and OldAppIsRunning do
    Result := SuppressibleMsgBox('The old ASUS Fan Controller is running.' + #13#10 +
      'Right-click its tray icon, choose Quit, then press OK.',
      mbInformation, MB_OKCANCEL, IDCANCEL) = IDOK;
end;

function RemoveTask(const Name: String): Boolean;
begin
  Result := RunPowerShell('if (Get-ScheduledTask -TaskName ''' + Name + ''' -ErrorAction SilentlyContinue) ' +
    '{ Unregister-ScheduledTask -TaskName ''' + Name + ''' -Confirm:$false }');
end;

function SwitchEngineTask(const Verb: String): Boolean;
begin
  Result := RunPowerShell('if (Get-ScheduledTask -TaskName ''{#EngineTask}'' -ErrorAction SilentlyContinue) ' +
    '{ ' + Verb + '-ScheduledTask -TaskName ''{#EngineTask}'' | Out-Null }');
end;

{ The task goes off first, or it would start the engine again within a minute. }
function StopEngine(const Folder: String): Boolean;
var
  Engine: String;
begin
  Engine := AddBackslash(Folder) + '{#EngineExe}';
  Result := SwitchEngineTask('Disable') and (not FileExists(Engine) or RunHidden(Engine, '--stop'));
  if not Result then
    SwitchEngineTask('Enable');
end;

{ The window holds nothing worth keeping, so it may be closed by force. }
procedure CloseWindowApp;
begin
  RunHidden(ExpandConstant('{sys}\taskkill.exe'), '/F /T /IM {#AppExe}');
end;

{ Presets, curve and logs of the engine: SYSTEM writes here, so normal users may only read. }
function LimitDataFolder: Boolean;
var
  Folder, Icacls: String;
begin
  Folder := ExpandConstant('{commonappdata}\AsusFanControlUI');
  Icacls := ExpandConstant('{sys}\icacls.exe');
  { A link planted by a user would point the engine at another folder; RemoveDir takes the link only. }
  if not RunPowerShell('if ((Test-Path -LiteralPath ''' + Folder + ''') -and ((Get-Item -LiteralPath ''' + Folder +
    ''' -Force).Attributes -band [IO.FileAttributes]::ReparsePoint)) { exit 1 }') then
    RemoveDir(Folder);
  { The owner may always change the rights, so the owner goes first. }
  Result := ForceDirectories(Folder) and
    RunHidden(Icacls, '"' + Folder + '" /setowner *S-1-5-32-544 /T /L /Q') and
    RunHidden(Icacls, '"' + Folder + '" /inheritance:r /grant:r *S-1-5-18:(OI)(CI)F *S-1-5-32-544:(OI)(CI)F *S-1-5-32-545:(OI)(CI)RX /Q') and
    RunPowerShell('Get-ChildItem -LiteralPath ''' + Folder + ''' -Force | ForEach-Object ' +
      '{ if ($_.Attributes -band [IO.FileAttributes]::ReparsePoint) { $_.Delete(); return }; & ''' + Icacls + ''' $_.FullName /reset /T /L /Q | Out-Null; if ($LASTEXITCODE) { exit 1 } }');
end;

{ At boot, and every minute as long as no copy runs: that brings a crashed engine back. }
function StartEngineTask: Boolean;
begin
  Result := RunPowerShell(
    '$Action = New-ScheduledTaskAction -Execute ([char]34 + ''' + ExpandConstant('{app}\{#EngineExe}') + ''' + [char]34); ' +
    '$Boot = New-ScheduledTaskTrigger -AtStartup; ' +
    '$Again = New-ScheduledTaskTrigger -Once -At ''2020-01-01'' -RepetitionInterval (New-TimeSpan -Minutes 1); ' +
    '$Principal = New-ScheduledTaskPrincipal -UserId ''S-1-5-18'' -LogonType ServiceAccount -RunLevel Highest; ' +
    '$Settings = New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -AllowStartIfOnBatteries ' +
    '-DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::Zero) -Hidden -Priority 4; ' +
    'Register-ScheduledTask -TaskName ''{#EngineTask}'' -Action $Action -Trigger $Boot,$Again -Principal $Principal ' +
    '-Settings $Settings -Description ''Controls the fans for ASUS Fan Controller.'' -Force | Out-Null; ' +
    'Start-ScheduledTask -TaskName ''{#EngineTask}''');
end;

{ -- install -- }

{ Empty when this PC has the ASUS driver that fan_control.py loads. }
function DeviceProblem: String;
var
  Maker, Store: String;
  Found: TFindRec;
begin
  Result := '';
  if not RegQueryStringValue(HKLM, 'HARDWARE\DESCRIPTION\System\BIOS', 'SystemManufacturer', Maker) or
    (Pos('ASUS', Uppercase(Maker)) = 0) then
  begin
    Result := 'This is not an ASUS PC (maker: ' + Maker + ').';
    exit;
  end;
  Store := ExpandConstant('{sys}\DriverStore\FileRepository\');
  if FindFirst(Store + 'asussci2.inf_amd64_*', Found) then
  try
    repeat
      if FileExists(Store + Found.Name + '\ASUSSystemAnalysis\AsusWinIO64.dll') then
        exit;
    until not FindNext(Found);
  finally
    FindClose(Found);
  end;
  Result := 'The ASUS fan driver was not found. Install MyASUS (the ASUS System Control Interface), then start Setup again.';
end;

function InitializeSetup: Boolean;
begin
  Result := IsOnlySetup and ContinueWithExisting and DeviceFits(DeviceProblem) and WaitForOldAppToQuit;
end;

{ A text stops the install before any file changes. }
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Running: String;
begin
  Result := SecureAppFolder;
  if Result <> '' then
    exit;
  Running := ExpandConstant('{app}');
  if Moving then
    Running := Existing.Folder;
  if not WaitForOldAppToQuit then
    Result := 'Quit the old ASUS Fan Controller from its tray icon, then start Setup again.'
  else if not RemoveTask('{#OldTask}') then
    Result := 'The startup task of the old version could not be removed.'
  else if not StopEngine(Running) then
    Result := 'The fan engine did not stop, so this version was not installed. Restart Windows, then start Setup again.'
  else
  begin
    EngineHeld := True;
    CloseWindowApp;
  end;
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep <> ssPostInstall then
    exit;
  if not LimitDataFolder then
    SuppressibleMsgBox('The settings folder could not be protected, so the fan engine was not started. ' +
      'The motherboard controls the fans. Start Setup again.', mbError, MB_OK, IDOK)
  else if StartEngineTask then
    EngineHeld := False
  else
    SuppressibleMsgBox('The fan engine could not be started. The motherboard controls the fans. Start Setup again.',
      mbError, MB_OK, IDOK);
  { From here on the task is either new or stays off on purpose. }
  EngineHeld := False;
  RemoveOldCopy(['{#AppExe}', '{#EngineExe}', 'THIRD_PARTY_NOTICES.txt']);
end;

procedure DeinitializeSetup;
begin
  if EngineHeld then
    SwitchEngineTask('Enable');
end;

{ -- uninstall -- }

procedure RemoveRunEntries;
var
  Users: TArrayOfString;
  Index: Integer;
begin
  if RegGetSubkeyNames(HKEY_USERS, '', Users) then
    for Index := 0 to GetArrayLength(Users) - 1 do
      RegDeleteValue(HKEY_USERS, Users[Index] + '\Software\Microsoft\Windows\CurrentVersion\Run', 'AsusFanController');
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usUninstall then
  begin
    if not StopEngine(ExpandConstant('{app}')) then
    begin
      SuppressibleMsgBox('The fan engine did not stop, so nothing was removed. Restart Windows, then try again.',
        mbError, MB_OK, IDOK);
      Abort;
    end;
    RemoveTask('{#EngineTask}');
    CloseWindowApp;
    RemoveRunEntries;
  end
  else if CurUninstallStep = usPostUninstall then
    if SuppressibleMsgBox('Remove your presets, curve and settings too?', mbConfirmation, MB_YESNO or MB_DEFBUTTON2, IDNO) = IDYES then
    begin
      DelTree(ExpandConstant('{commonappdata}\AsusFanControlUI'), True, True, True);
      DelTree(ExpandConstant('{localappdata}\AsusFanController'), True, True, True);
    end;
end;
