"""Makes dist/AsusFanController-Portable.zip from the built programs and the files in this folder."""
import shutil
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
APP = "AsusFanController"
EXTRA = ["portable/Start.bat", "portable/Stop fan engine.bat", "portable/engine.ps1", "portable/README.txt",
         "THIRD_PARTY_NOTICES.txt"]

# ASUS owns it, so it must not be shared; an engine that ran in dist leaves it there.
if found := list((ROOT / "dist" / APP).rglob("AsusWinIO64.dll")):
    raise SystemExit(f"Build again first: {found[0]} must not be in the ZIP.")
archive = shutil.make_archive(str(ROOT / "dist" / f"{APP}-Portable"), "zip", ROOT / "dist", APP)
with ZipFile(archive, "a", ZIP_DEFLATED) as zipped:
    for name in EXTRA:
        zipped.write(ROOT / name, f"{APP}/{Path(name).name}")
print(archive)
