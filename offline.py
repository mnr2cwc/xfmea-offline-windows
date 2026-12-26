"""Offline Windows launcher. Only the optional UI needs third-party packages."""
import os
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "connector"


def find_installation():
    configured = os.environ.get("XFMEA_API_DIR")
    machine_default = Path(r"C:\Program Files (x86)\ReliaSoft\ReliaSoft 2023")
    if configured:
        folders = [Path(configured.strip('"')), machine_default]
    else:
        folders = [machine_default,
                   *[Path(os.environ[var]) / "ReliaSoft" / "ReliaSoft 2023"
                     for var in ("ProgramFiles(x86)", "ProgramFiles", "ProgramW6432")
                     if os.environ.get(var)]]
    while True:
        for folder in folders:
            if folder.is_absolute() and all((folder / dll).is_file() for dll in
                                            ("RSDB.DLL", "RSOfficeDataStructures.DLL")):
                return folder
        print("Could not locate RSDB.DLL and RSOfficeDataStructures.DLL.")
        path = input("Paste your trusted ReliaSoft 2023 installation folder or press Enter to exit\n> ")
        if not path.strip():
            raise SystemExit("No installation folder selected.")
        folders = [Path(path.strip().strip('"'))]


def run(action):
    sys.path.insert(0, str(SOURCE))
    if action == "--tests":
        suite = unittest.defaultTestLoader.discover(str(SOURCE))
        if not suite.countTestCases():
            raise SystemExit("No tests discovered.")
        result = unittest.TextTestRunner(verbosity=2).run(suite)
        return int(not result.wasSuccessful())
    os.environ["XFMEA_API_DIR"] = str(find_installation())
    from streamlit.web import cli
    sys.argv = ["streamlit", "run", str(SOURCE / "streamlit_app.py"),
                "--server.address=127.0.0.1", "--browser.serverAddress=127.0.0.1",
                "--server.headless=false", "--server.showEmailPrompt=false",
                "--browser.gatherUsageStats=false", "--theme.base=light",
                "--server.fileWatcherType=none"]
    return cli.main()


def main():
    os.chdir(ROOT)
    if sys.argv[1:] == ["--tests"]:
        return run("--tests")
    if sys.argv[1:]:
        raise SystemExit("Usage: offline.py [--tests]")
    if sys.platform != "win32" or sys.maxsize <= 2**32:
        raise SystemExit("Use 64-bit Python on Windows for the XFMEA interface.")
    from importlib.util import find_spec
    if find_spec("streamlit") is None:
        raise SystemExit("Optional UI unavailable. See README.md for Streamlit setup.")
    return run("--app")


if __name__ == "__main__":
    sys.exit(main())
