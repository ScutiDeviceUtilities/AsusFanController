# AsusFanController

Project note: `Brain/Projects/AsusFanController.md` in the Obsidian vault (`../../Brain/` from this folder).

## Agent instructions
This file is the one instruction file for every coding agent. Codex reads it directly; `CLAUDE.md` only imports it (`@AGENTS.md`) for Claude Code. Edit this file, never `CLAUDE.md`.

## Safety around the fans
- Never end `AsusFanEngine.exe` by force: disable its task, then run `AsusFanEngine.exe --stop`. After a kill the fans may keep their last speed.
- Only one program may hold the driver. Do not start the engine or load `AsusWinIO64.dll` while another copy or the old `AsusFanControlUI.exe` runs.
- `engine/` and `fan_control.py` import no Qt; `build.spec` stops the build otherwise.
- The window never offers the engine's `stop` command.
