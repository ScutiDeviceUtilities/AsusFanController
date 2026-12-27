[Code]
{ What an app with an engine that runs as SYSTEM needs: a folder normal users cannot change, and the question who gets
  the shortcuts. Shared by copy: AcerFanController, AsusFanController. Include after installer_existing.iss.
  The script itself defines AppFolder. }

var
  UsersPage: TInputOptionWizardPage;
  SameAccount: Boolean;  { Setup runs as the user who started it, not as another administrator }

function RunHidden(const FileName, Params: String): Boolean;
var
  ExitCode: Integer;
begin
  Result := Exec(FileName, Params, '', SW_HIDE, ewWaitUntilTerminated, ExitCode) and (ExitCode = 0);
end;

function PowerShellExe: String;
begin
  Result := ExpandConstant('{sys}\WindowsPowerShell\v1.0\powershell.exe');
end;

function PowerShellParams(const Script: String): String;
begin
  Result := '-NoProfile -NonInteractive -Command "$ErrorActionPreference = ''Stop''; ' + Script + '"';
end;

function PowerShellCode(const Script: String): Integer;
begin
  if not Exec(PowerShellExe, PowerShellParams(Script), '', SW_HIDE, ewWaitUntilTerminated, Result) then
    Result := -1;
end;

function RunPowerShell(const Script: String): Boolean;
begin
  Result := PowerShellCode(Script) = 0;
end;

{ -- users -- }

function ForAllUsers: Boolean;
begin
  Result := UsersPage.SelectedValueIndex = 1;
end;

procedure CreateUsersPage;
var
  ExitCode: Integer;
begin
  { "Only me" would mean the administrator when another account approved Setup. }
  SameAccount := ExecAsOriginalUser(PowerShellExe, PowerShellParams('if ([Environment]::GetFolderPath(''Programs'') -ne ''' +
    ExpandConstant('{userprograms}') + ''') { exit 3 }'), '', SW_HIDE, ewWaitUntilTerminated, ExitCode) and (ExitCode = 0);
  UsersPage := CreateInputOptionPage(wpSelectDir, 'Select Users', 'Who should get the shortcuts?',
    'The fan engine always works for the whole PC, because there is one set of fans. Each user can turn on ' +
    '"Start with Windows" in the settings of the app.', True, False);
  UsersPage.Add('Only me');
  UsersPage.Add('All users of this PC');
  UsersPage.CheckListBox.ItemEnabled[0] := SameAccount;
  { Versions without this question installed for all users. }
  if GetPreviousData('ShortcutsFor', 'all') = 'me' then
    UsersPage.SelectedValueIndex := 0
  else
    UsersPage.SelectedValueIndex := 1;
end;

function ShortcutFolder(Kind: String): String;
begin
  if ForAllUsers then
    Result := ExpandConstant('{common' + Kind + '}')
  else
    Result := ExpandConstant('{user' + Kind + '}');
end;

{ An update by another administrator leaves the shortcuts of "Only me" as they are. }
function ShortcutsFit: Boolean;
begin
  Result := ForAllUsers or SameAccount;
end;

procedure RegisterPreviousData(PreviousDataKey: Integer);
begin
  if ForAllUsers then
    SetPreviousData(PreviousDataKey, 'ShortcutsFor', 'all')
  else
    SetPreviousData(PreviousDataKey, 'ShortcutsFor', 'me');
end;

{ -- folder -- }

{ PowerShell takes each of these as the end of a text. }
function HasQuote(const Folder: String): Boolean;
var
  Index: Integer;
begin
  Result := Pos('''', Folder) > 0;
  for Index := $2018 to $201B do
    Result := Result or (Pos(Chr(Index), Folder) > 0);
end;

{ Empty when no normal user can change, rename or replace the folder or one above it. UsedByUs: it may hold files. }
function FolderProblem(const Folder: String; const UsedByUs: Boolean): String;
var
  Keep: String;
begin
  Keep := '$false';
  if UsedByUs then
    Keep := '$true';
  if HasQuote(Folder) then
  begin
    Result := 'The name of the folder must not contain a quote.';
    exit;
  end;
  { Rights: 0x100D0040 is delete, delete children, change rights, take ownership and full control. A drive cannot be
    deleted, so delete does not count there. In the folder itself writing counts too. }
  case PowerShellCode('$App = ''' + RemoveBackslashUnlessRoot(Folder) + '''; $Keep = ' + Keep + '; ' +
    '$Safe = ''S-1-5-18'',''S-1-5-32-544'',''S-1-3-0'',''S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464''; ' +
    '$Sid = [Security.Principal.SecurityIdentifier]; $Root = [IO.Path]::GetPathRoot($App); ' +
    'if ($Root -notmatch ''^[A-Za-z]:\\$'') { exit 2 }; $Drive = [IO.DriveInfo]$Root; ' +
    'if ($Drive.DriveType -ne ''Fixed'' -or $Drive.DriveFormat -notin ''NTFS'',''ReFS'') { exit 2 }; ' +
    'if ([IO.File]::Exists($App) -or (-not $Keep -and [IO.Directory]::Exists($App) -and ' +
    '[IO.Directory]::GetFileSystemEntries($App).Count)) { exit 3 }; ' +
    'for ($Dir = $App; $Dir; $Dir = [IO.Path]::GetDirectoryName($Dir)) { ' +
    'if (-not [IO.Directory]::Exists($Dir) -or ($Dir -eq $App -and -not $Keep)) { continue }; ' +
    'if ($Dir -ne $Root -and ([IO.File]::GetAttributes($Dir) -band [IO.FileAttributes]::ReparsePoint)) { exit 4 }; ' +
    '$Bad = 0x100D0040; if ($Dir -eq $Root) { $Bad = 0x100C0040 }; if ($Dir -eq $App) { $Bad = 0x100D0156 }; ' +
    '$Acl = [IO.Directory]::GetAccessControl($Dir); if ($Acl.GetOwner($Sid).Value -notin $Safe) { exit 4 }; ' +
    'foreach ($Rule in $Acl.GetAccessRules($true, $true, $Sid)) { if ($Rule.AccessControlType -eq ''Allow'' -and ' +
    '-not ([int]$Rule.PropagationFlags -band 2) -and $Rule.IdentityReference.Value -notin $Safe -and ' +
    '([int]$Rule.FileSystemRights -band $Bad)) { exit 4 } } }') of
    0: Result := '';
    2: Result := 'Choose a folder on a built-in drive of this PC that uses NTFS.';
    3: Result := 'This folder already holds other files. Choose a new or empty folder.';
    4: Result := 'Other users of this PC could change or replace this folder, and the fan engine runs with full rights. ' +
         'Choose a folder in Program Files, or a new one directly on a drive, such as D:\{#AppFolder}.';
  else
    Result := 'The rights of this folder could not be checked. Choose another folder.';
  end;
end;

{ Our own copy, or files that an earlier one left in the default folder. }
function IsOurFolder(const Folder: String): Boolean;
begin
  Result := KeepsFolder or (CompareText(Folder, ExpandConstant('{#SetupSetting("DefaultDirName")}')) = 0);
end;

{ Makes the folder with its rights in one step, so nobody can put a file in between. Checked again after that. }
function SecureAppFolder: String;
var
  Folder: String;
begin
  Folder := RemoveBackslashUnlessRoot(ExpandConstant('{app}'));
  Result := PlaceProblem(Folder);
  if (Result = '') and Moving and not ShortcutsFit then
    Result := 'The shortcuts belong to another account. Start Setup from that account to move the app.';
  if Result = '' then
    Result := FolderProblem(Folder, IsOurFolder(Folder));
  if Result <> '' then
    exit;
  if RunPowerShell('$App = ''' + Folder + '''; ' +
    'if ([IO.Directory]::Exists($App)) { if ([IO.Directory]::GetFileSystemEntries($App).Count) { exit 0 }; [IO.Directory]::Delete($App) }; ' +
    '$Acl = [Security.AccessControl.DirectorySecurity]::new(); ' +
    '$Acl.SetSecurityDescriptorSddlForm(''O:BAG:BAD:P(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)(A;OICI;0x1200a9;;;BU)''); ' +
    '[void][IO.Directory]::CreateDirectory($App, $Acl)') then
    Result := FolderProblem(Folder, True)
  else
    Result := 'The folder could not be made. Choose another folder.';
end;

{ -- device -- }

{ Before any file changes. An installed copy can still be uninstalled, that question comes first. }
function DeviceFits(const Problem: String): Boolean;
begin
  Result := Problem = '';
  if not Result then
    SuppressibleMsgBox('{#SetupSetting("AppName")} cannot be installed on this PC.' + #13#10#13#10 + Problem, mbCriticalError, MB_OK, IDOK);
end;

{ -- wizard pages -- }

procedure InitializeWizard;
begin
  CreateUsersPage;
end;

function ShouldSkipPage(PageID: Integer): Boolean;
begin
  Result := ((PageID = UsersPage.ID) and Existing.Found) or ((PageID = wpSelectDir) and KeepsFolder);
end;

function NextButtonClick(CurPageID: Integer): Boolean;
var
  Problem: String;
begin
  Result := True;
  if (CurPageID <> wpSelectDir) or WizardSilent then
    exit;
  Problem := PlaceProblem(WizardDirValue);
  if Problem = '' then
    Problem := FolderProblem(WizardDirValue, IsOurFolder(RemoveBackslashUnlessRoot(WizardDirValue)));
  Result := Problem = '';
  if not Result then
    MsgBox(Problem, mbError, MB_OK);
end;
