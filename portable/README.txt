ASUS Fan Controller, portable version

1. Unpack the whole folder to a place of your own, for example Documents.
2. Quit an older AsusFanControlUI.exe from its tray icon.
3. Run Start.bat. Windows asks for an administrator, because the fan driver
   needs it. The window opens.

The fan engine keeps running when you quit the window. Run "Stop fan engine.bat"
to give the fans back to the motherboard, and always before you move or delete
this folder. Never end the engine in Task Manager.

Nothing starts by itself after a restart of Windows: run Start.bat again. The
switch "Start with Windows" in Settings opens only the window, not the engine.
For an engine that starts with Windows, use the installer.

Presets, curve and log are in %ProgramData%\AsusFanControlUI, window settings
in %LOCALAPPDATA%\AsusFanController. The key for AI agents, if you made one, is
in Windows Credential Manager. Needs MyASUS.
