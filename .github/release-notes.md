Controls the fans of ASUS laptops. Needs Windows 10 or 11 (64-bit) and MyASUS.

The installer and the portable version have not yet been tested with real fans.

## Before you install
Quit an old `AsusFanControlUI.exe` from its tray icon, and do not start it again afterwards: both would set the fans.

## Install
Run `AsusFanController-Setup.exe` as administrator. The fan engine then starts with Windows. When the app is already installed, Setup offers to update, repair, move or uninstall it.

## Portable
1. Unpack `AsusFanController-Portable.zip` to a place of your own, for example Documents.
2. Run `Start.bat`. It asks for an administrator to start the fan engine. After a restart of Windows, run it again.
3. Run `Stop fan engine.bat` before you move or delete the folder. Settings stay in Windows, not in the folder.

The files are not code-signed, so SmartScreen may warn. To check a download, compare its SHA256 with the `.sha256` file of the same name.
