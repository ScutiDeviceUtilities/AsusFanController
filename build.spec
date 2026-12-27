# PyInstaller spec: two programs in one folder, dist/AsusFanController, wrapped into an installer by installer.iss.
#   AsusFanController.exe  the window, with the user's own rights
#   AsusFanEngine.exe      runs as SYSTEM, so it holds no Qt
# Build with: pyinstaller build.spec
import os

from PyInstaller.utils.hooks import collect_submodules, copy_metadata

ICON = "src/asusfancontrol/assets/fan.ico"
QT = ("pyside6", "shiboken6", "qt6")

# build.ps1 makes the pages first; without them the window stays empty.
if not os.path.isfile("frontend/dist/index.html"):
    raise SystemExit("frontend/dist is missing. Run: pnpm build (in frontend)")

# AsusWinIO64.dll is ASUS-owned and not bundled: the engine copies it from the driver store at every start.
window = Analysis(
    ["run.py"],
    pathex=["src"],
    datas=[("src/asusfancontrol/assets/fan.png", "asusfancontrol/assets"), ("frontend/dist", "frontend/dist"),
           ("pyproject.toml", ".")]
    + copy_metadata("mcp"),
    hiddenimports=collect_submodules("keyring.backends") + collect_submodules("win32ctypes"),
)
engine = Analysis(["src/asusfancontrol/engine/__main__.py"], pathex=["src"], excludes=["PySide6", "shiboken6"])

found = [
    name for part in (engine.pure, engine.binaries, engine.datas) for name, *_ in part
    if any(word in name.lower() for word in QT)
]
if found:
    raise SystemExit(f"The engine must hold no Qt files, but has: {found[:5]}")


def program(analysis, name):
    return EXE(PYZ(analysis.pure), analysis.scripts, [], exclude_binaries=True, name=name, upx=False, console=False, icon=ICON)


COLLECT(
    program(window, "AsusFanController"),
    window.binaries,
    window.datas,
    program(engine, "AsusFanEngine"),
    engine.binaries,
    engine.datas,
    name="AsusFanController",
    upx=False,
)
