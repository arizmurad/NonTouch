"""Desktop entry point for Windows pythonw.exe."""
import ctypes
import os
from pathlib import Path
import runpy
import sys
import traceback


def launch():
    root = Path(__file__).resolve().parent
    os.chdir(root)
    try:
        with (root / ".venv" / "NonTouch.log").open("a", encoding="utf-8") as log:
            sys.stdout = sys.stderr = log
            try:
                runpy.run_path(str(root / "main.py"), run_name="__main__")
            except SystemExit as exc:
                if exc.code:
                    ctypes.windll.user32.MessageBoxW(None, str(exc), "NonTouch", 0x40)
            except Exception:
                traceback.print_exc(file=log)
                raise
    except Exception as exc:
        ctypes.windll.user32.MessageBoxW(None, f"{exc}\n\nRun Install.cmd to repair setup. Check .venv/NonTouch.log for details.", "NonTouch", 0x10)


if __name__ == "__main__":
    launch()
