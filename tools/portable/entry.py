"""Console entry point for the self-contained distributions."""

import asyncio
import os
from pathlib import Path
import shutil
import subprocess
import sys

from ntc_lut.cli import main


def launch_terminal() -> bool:
    """Handle a Linux file manager launch without capturing pipelines or CLI calls."""
    if not (os.getenv("DISPLAY") or os.getenv("WAYLAND_DISPLAY")):
        return False
    if os.getenv("NTC_LUT_TERMINAL") or os.getenv("CI"):
        return False
    null = os.stat(os.devnull)
    if any(not os.path.samestat(os.fstat(fd), null) for fd in (0, 1)):
        return False

    env = os.environ.copy()
    env["NTC_LUT_TERMINAL"] = "1"
    env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
    # The terminal must use its own shared libraries after this process exits.
    env.pop("LD_LIBRARY_PATH", None)
    if "LD_LIBRARY_PATH_ORIG" in env:
        env["LD_LIBRARY_PATH"] = env.pop("LD_LIBRARY_PATH_ORIG")
    for name, flag in (("xdg-terminal-exec", "--"), ("x-terminal-emulator", "-e"),
                       ("gnome-terminal", "--"), ("konsole", "-e"), ("xterm", "-e")):
        terminal = shutil.which(name)
        if terminal:
            try:
                subprocess.Popen([terminal, flag, sys.executable], env=env, start_new_session=True)
                return True
            except OSError:
                continue
    return False


async def check_terminal() -> None:
    """Verify the bundled Textual widgets, stylesheet and calculation in memory."""
    from ntc_lut.tui.app import GeneratorApp
    from ntc_lut.tui.widgets import Export

    app = GeneratorApp()
    async with app.run_test(size=(110, 42)) as pilot:
        await pilot.press("f2")
        await app.workers.wait_for_complete()
        await pilot.press("f3")
        if not isinstance(app.screen, Export) or app.table is None or len(app.table.counts) != 20:
            raise RuntimeError("Unable to generate the sample and open the export dialog.")
    print("Terminal self-test passed.")


def run() -> int:
    if sys.argv[1:] == ["--licenses"]:
        sys.stdout.buffer.write(Path(__file__).with_name("LICENSES.txt").read_bytes())
        return 0
    if sys.argv[1:] == ["--self-test"]:
        asyncio.run(check_terminal())
        return 0
    if sys.platform == "linux" and len(sys.argv) == 1 and launch_terminal():
        return 0
    return main()


if __name__ == "__main__":
    raise SystemExit(run())
