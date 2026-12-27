# AsusFanController

Project note: `Brain/Projects/AsusFanController.md` in the Obsidian vault (`../../Brain/` from this folder).

- Every release has an installer and a portable ZIP, each with a `.sha256` file.
- `src/asusfancontrol/agents/` is shared by copy with TapoControl (`src/agents/`): change both. `installer_existing.iss` is shared by copy with AcerFanController and TapoControl, `installer_engine.iss` with AcerFanController. `agent_tools.py` holds what is specific to this app.
- The MCP server runs in the window program only, on `127.0.0.1:26514`, never in the engine. Never add a tool that stops the engine or changes the MCP switches, and never send the key to the page.

## Agent instructions
This file is the one instruction file for every coding agent. Codex reads it directly; `CLAUDE.md` only imports it (`@AGENTS.md`) for Claude Code. Edit this file, never `CLAUDE.md`.

## Keyboard light
- Only through the documented Aura SDK (`aura.sdk.1`) and only in the window program: the SDK loads into the process, and a crash there must not end the engine. Never write to the keyboard directly, and never stop or change Armoury Crate or its services.

## Safety around the fans
- Never end `AsusFanEngine.exe` by force: disable its task, then run `AsusFanEngine.exe --stop`. After a kill the fans may keep their last speed.
- Only one program may hold the driver. Do not start the engine or load `AsusWinIO64.dll` while another copy or the old `AsusFanControlUI.exe` runs.
- `engine/` and `fan_control.py` import no Qt; `build.spec` stops the build otherwise.
- The window never offers the engine's `stop` command.
