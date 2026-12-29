# ASUS Fan Controller

A Windows app that controls the fans of ASUS laptops: live temperature and
speeds, presets, your own fan curve and a tray icon.

It is two programs:

- **`AsusFanEngine.exe`** holds the fan driver. A scheduled task starts it with
  Windows as SYSTEM, which the driver needs, and again within a minute if it
  crashed. It applies the curve and the heat guard, also when nobody has the
  window open.
- **`AsusFanController.exe`** is the window and the tray icon. It runs with your
  own rights, never asks for an administrator, and talks to the engine over a
  local named pipe. Quitting it does not change the fans.

Built on top of [Karmel0x/AsusFanControl](https://github.com/Karmel0x/AsusFanControl):
it makes the same driver calls as that project's CLI, but does not bundle or run
it. Credits are in [`THIRD_PARTY_NOTICES.txt`](THIRD_PARTY_NOTICES.txt).

`AsusWinIO64.dll` is not redistributable, so it is not bundled. The engine
copies it from the local ASUS driver store at every start, see
[`fan_control.py`](src/asusfancontrol/fan_control.py).

## Requirements

- Windows 10 or 11, 64-bit
- MyASUS / ASUS System Control Interface (provides the driver; the ASUS System
  Analysis service must be running)
- To build: Python 3.11+ with uv, Node with pnpm, and Inno Setup

## Features

- **Automatic (Default)**: the motherboard controls the fans
- **Automatic (Override)**: a curve from temperature to speed, moved by mouse,
  keyboard or numbers. It follows the hotter of CPU and NVIDIA GPU. Never below 20 %, and 100 % when 90 °C lasts.
  Short temperature jumps do not move the fans up and down
- **Manual**: one slider per fan. At 90 °C all fans go to 100 % until the CPU is
  below 80 °C
- A dial with the temperature and fan speed of CPU and GPU, in colours you
  choose. The GPU temperature needs an NVIDIA GPU
- **Keyboard light**: follows the colours of the dial, or your own colour for each
  range of CPU or GPU temperature, with brightness and smooth changes
- Built-in presets (Silent, Balanced, Performance, Turbo) and your own
- Temperature and speed of the last hour in one graph with zoom, also recorded while the window is minimized or in the tray
- A hardware report to copy when the fans do not act as they should
- Start with Windows, in the tray

## Install

Run `AsusFanController-Setup.exe`. It needs an administrator.

- Setup stops on a PC that is not from ASUS or has no ASUS fan driver (MyASUS).
- It asks for the folder. It takes only one that normal users cannot change,
  because the engine runs as SYSTEM: Program Files, or a new folder directly on a
  drive such as `D:\AsusFanController`.
- It asks who gets the shortcuts: only you, or all users. The engine always works
  for the whole PC.

Setup asks you to quit the old app
from its tray icon first, and stops a running engine safely before an update.
Presets, curve and settings of the old app are kept.

Do not start an old `AsusFanControlUI.exe` beside this one: both would set the
fans.

### Portable version

Unpack `AsusFanController-Portable.zip` and run `Start.bat`. It asks for an
administrator to start the fan engine, then opens the window. Nothing starts
again after a restart of Windows. Run `Stop fan engine.bat` before you move or
delete the folder. Settings stay in the same places as below, not in the folder.
Use the installer when you can: its engine sits where normal users and their
programs cannot change it.

The files are not code-signed, so SmartScreen may warn. To check a download
against `AsusFanController-Setup.exe.sha256`:

```powershell
(Get-FileHash .\AsusFanController-Setup.exe -Algorithm SHA256).Hash.ToLower()
```

### Update

Settings, `Check for updates` asks GitHub for the newest version and can open
its download page. The app does this only when you press the button. Installed:
run the new Setup and choose Update; it can also repair, move or uninstall. Portable: run `Stop fan engine.bat`, then replace the folder.

## Fan speed range

The RPM scale on the dial starts and ends at the two speeds under Settings,
`Fan speed range`. `Detect` measures them: the laptop's own speed for up to 2
minutes, then full speed for up to 30 seconds. Start it while the laptop is cool
and idle, because its own speed rises with the heat. Your mode comes back at the
end. `Stop`, or any change of mode or speed, ends it early. The range does not
limit the fans; the percent in Automatic (Default) comes from the highest speed.

## Keyboard light and Armoury Crate

The keyboard light is off at first. It goes through Armoury Crate's own lighting
service (ASUS's Aura SDK), so Armoury Crate must be installed and running.

- While it is on, Armoury Crate hands its lights over and its own effect waits.
  This may also pause the effects of other Aura devices, such as a mouse.
- When you turn it off or quit the app, the lights go back to Armoury Crate.
- The window program does this, so it must run; the tray is enough.
- Armoury Crate decides which devices other apps may colour. On some laptops it
  does not offer the keyboard; the Keyboard page then says so.
- The keyboard follows the CPU or the GPU. A keyboard with separate lights also gets
  **CPU left, GPU right**, once the light has been on: only then does the app know the
  keyboard. While the GPU is off, that choice follows the CPU.
- Tested on a TUF Gaming A16 (FA607NUG): Armoury Crate offers its keyboard as one
  light, so it follows one chip. Not yet tested on a keyboard with more lights.

## AI agents (MCP)

The MCP page lets AI agents on this computer use the app. It is off at first.
There is a switch for everything, one per category and one per tool; a tool
works only when all three are on. After the first switch only the reading tools
are on. No tool can stop the engine, and the heat guard and the curve limits
hold for agents too.

Press `Copy for Claude Code` and run the copied command, or `Copy for Codex` and
add the lines to `config.toml`. The copied text holds a secret key: whoever has
it can use the tools that are on. `New key` ends the access of every agent. The
window program must run (the tray is enough). Address:
`http://127.0.0.1:26514/mcp`.

## Where things are stored

| What | Where |
|---|---|
| Presets, curve, mode, keyboard light, engine settings and engine log | `%ProgramData%\AsusFanControlUI` (users may only read it) |
| Theme, browser files and window log | `%LOCALAPPDATA%\AsusFanController` |
| Start with Windows | `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`, value `AsusFanController` |
| MCP switches | `%LOCALAPPDATA%\AsusFanController\window.ini` |
| MCP key | Windows Credential Manager, `ASUS Fan Controller MCP` |
| Engine | scheduled task `AsusFanEngine` |

To stop the engine by hand, disable the task and run
`AsusFanEngine.exe --stop` as administrator. It hands the fans back to the
motherboard. Never end it in Task Manager: the fans may keep their last speed.

## Development

```bash
uv sync
cd frontend && pnpm install && pnpm build && cd ..
uv run run.py
```

The window works without an engine and then says that it is not running.

For work on the pages, run `pnpm dev` in `frontend/`:

- http://localhost:26512 in a browser shows sample data. `?demo=missing`,
  `?demo=starting` and `?demo=hot` show the other states.
- `uv run run.py --dev` shows the same server in the real window.

Tests: `uv run pytest`.

## Build

Run `build.bat` (`--skip-tests` skips the tests). It makes the pages, both
programs in `dist\AsusFanController\`, `dist\AsusFanController-Portable.zip` and
`dist\AsusFanController-Setup.exe`.
[`build.spec`](build.spec) stops when the engine would contain Qt files.

To publish a release, push a version tag; the Release workflow builds and
attaches the installer and the portable ZIP. The version is in `pyproject.toml` and `installer.iss`.

## Project layout

```
src/asusfancontrol/
  engine/            the fan engine: loop, commands, pipe server, heat guard (no Qt)
  fan_control.py     the only module that talks to the fan driver
  engine_client.py   the window's side of the pipe
  aura.py            colours the keyboard through Armoury Crate's Aura SDK
  light_worker.py    runs the keyboard light (keyboard_light.py) on its own thread
  gpu_sensor.py      temperature of an NVIDIA GPU, read by the engine
  laptop.py          model and BIOS version, for the hardware report
  fan_state.py       newest engine state, for the pages and the tray
  app_api.py         methods the pages may call
  agent_tools.py     what AI agents may do
  agents/            MCP server, its switches and key (same files as in TapoControl)
  web/               the window that shows the pages, and its bridge
  tray.py, instance.py, autostart.py, main.py
frontend/            the pages (Vue, TypeScript, Vite)
  src/fans/          fan modes, curve editor, presets, history
  src/gauge/         the dial and its colours
  src/keyboard/      keyboard light settings
  src/views/         one file per page
  src/ui/, src/charts/, src/shell/   shared parts from ConsoleTemplate
installer.iss        installer, engine task and folder rights
installer_existing.iss  its part for update, repair, move, uninstall and one Setup at a time
installer_engine.iss    its part for the safe folder and the users
portable/            start and stop files of the portable ZIP, and the script that makes it
```
