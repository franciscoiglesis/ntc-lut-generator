# The staging directory contains the license text and native icon resources.
from pathlib import Path
import sys

from PyInstaller.utils.hooks import collect_data_files, collect_submodules, copy_metadata

stage = Path(DISTPATH)
analysis = Analysis(
    [str(Path(SPECPATH) / "entry.py")],
    datas=[(str(stage / "LICENSES.txt"), "."), *collect_data_files("ntc_lut"),
           *copy_metadata("ntc-lut-generator"), *copy_metadata("textual")],
    hiddenimports=collect_submodules("textual.widgets"),
    excludes=["PIL", "tkinter"],
)
# Omit installer records, build caches and local project URLs. Licenses are bundled separately.
data = [item for item in analysis.datas
        if ".dist-info" not in item[0] or Path(item[0]).name == "METADATA"]
resources = {}
if sys.platform == "win32":
    resources = dict(icon=str(stage / "ntc-lut.ico"), version=str(stage / "version.txt"))

EXE(PYZ(analysis.pure), analysis.scripts, analysis.binaries, data, [],
    name="ntc-lut", console=True, upx=False, **resources)
