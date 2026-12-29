Controls the fans of ASUS laptops. Needs Windows 10 or 11 (64-bit) and MyASUS.

The installer has been tested with real fans on one laptop, a TUF Gaming A16 (FA607NUG); the portable version has not. When something is wrong, copy the report on the Hardware page and send it along.

## Fan speed range: not yet tested on an ASUS laptop
`Detect` in Settings measures the lowest and highest speed of your fans, so the RPM scale on the dial and the percent in Automatic (Default) fit them. It takes up to 2.5 minutes and ends with loud full speed. Start it while the laptop is cool and idle. `Stop`, or any change of mode or speed, ends it early.

## Keyboard light: tested on one ASUS laptop
The Keyboard page colours the keyboard by temperature. It is off at first and needs Armoury Crate, because it goes through ASUS's own Aura SDK. While it is on, effects of other Aura devices may pause; turn it off or quit the app and Armoury Crate gets the lights back. On some laptops Armoury Crate does not offer the keyboard to other apps, and the page then says so.
The app now also finds laptop keyboards that Windows Dynamic Lighting drives, such as the one of the TUF Gaming A16. Armoury Crate offers that keyboard as one light, so it gets one colour.
The keyboard follows the CPU or the GPU. On a keyboard with separate lights, **CPU left, GPU right** splits it between the two chips; the choice appears once the light has been on. The app works out the halves from ASUS's documentation, so please report a keyboard where they are wrong.
The GPU temperature, on the dial and for the curve, needs an NVIDIA GPU. The curve follows the hotter of CPU and GPU.

## Before you install
Quit an old `AsusFanControlUI.exe` from its tray icon, and do not start it again afterwards: both would set the fans.

## Install
Run `AsusFanController-Setup.exe` as administrator. The fan engine then starts with Windows. When the app is already installed, Setup offers to update, repair, move or uninstall it.

## Portable
1. Unpack `AsusFanController-Portable.zip` to a place of your own, for example Documents.
2. Run `Start.bat`. It asks for an administrator to start the fan engine. After a restart of Windows, run it again.
3. Run `Stop fan engine.bat` before you move or delete the folder. Settings stay in Windows, not in the folder.

The files are not code-signed, so SmartScreen may warn. To check a download, compare its SHA256 with the `.sha256` file of the same name.
