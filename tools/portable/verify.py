"""Smoke-test a native download in a clean directory without Python on PATH."""

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import tomllib


def verify(asset: Path, folder: Path) -> None:
    if asset.suffix == ".zip":
        subprocess.run(["ditto", "-x", "-k", asset, folder], check=True)
        app = folder / "NTC LUT Generator.app"
        subprocess.run(["codesign", "--verify", "--deep", "--strict", app], check=True)
        assert (app / "Contents/Resources/ntc-lut.icns").is_file()
        binary = app / "Contents/MacOS/ntc-lut"
    else:
        binary = folder / asset.name
        shutil.copy2(asset, binary)
        binary.chmod(0o755)
    env = {k: v for k, v in os.environ.items() if not k.startswith(("PYTHON", "VIRTUAL_ENV", "CONDA"))}
    env["PATH"] = str(folder)
    if os.name == "nt":
        env["PATH"] = str(Path(os.environ["SystemRoot"]) / "System32")

    def run(*args: str, status: int = 0) -> str:
        result = subprocess.run([binary, *args], cwd=folder, env=env, timeout=45,
                                capture_output=True, encoding="utf-8", errors="replace")
        assert result.returncode == status, (args, result.returncode, result.stderr, result.stdout[:500])
        return result.stdout

    with Path("pyproject.toml").open("rb") as project:
        version = tomllib.load(project)["project"]["version"]
    assert run("--version").strip() == f"ntc-lut {version}"
    assert "generate" in run() and "generate" in run("--help")
    assert "Apache License" in run("--licenses")
    assert "passed" in run("--self-test")
    pairs = "generate --beta-pair 50 3380 --beta-pair 85 3434".split()
    for position, first, last in (("top", 1556, 7152), ("bottom", 6635, 1039)):
        csv = run(*pairs, "--orientation", position, "--format", "csv", "--verbose").splitlines()
        assert len(csv) == 21 and csv[0] == "temp_C,counts"
        assert csv[1] == f"-10,{first}" and csv[-1] == f"85,{last}"
    run(*pairs, "-o", "NTC table.h")
    assert "uint16_t ntc_lut[]" in (folder / "NTC table.h").read_text()
    run(*pairs, "-o", "NTC table.h", status=1)
    compile(run(*pairs, "--format", "python"), "table.py", "exec")
    run("generate", "--beta", "-1", status=2)
    print(f"Passed portable checks for {asset.name}")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="NTC LUT ") as directory:
        verify(Path(sys.argv[1]).resolve(), Path(directory))
