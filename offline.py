"""Offline Windows launcher. Run the source in this checkout with local wheels."""
import os
from pathlib import Path
import subprocess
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
        return int(not result.wasSuccessful() or bool(result.skipped))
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
    if sys.argv[1:] in (["--run", "--tests"], ["--run", "--app"]):
        return run(sys.argv[2])
    if sys.argv[1:] not in ([], ["--tests"]):
        raise SystemExit("Usage: offline.py [--tests]")
    if sys.platform != "win32" or sys.version_info[:2] != (3, 12) or sys.maxsize <= 2**32:
        raise SystemExit("Install 64-bit Python 3.12 for Windows x64.")
    python = ROOT / ".venv-rsdb" / "Scripts" / "python.exe"
    if not python.is_file():
        subprocess.run([sys.executable, "-I", "-m", "venv", ".venv-rsdb"], check=True)
    pip = [str(python), "-I", "-m", "pip", "--isolated", "--disable-pip-version-check"]
    subprocess.run([*pip, "install", "--no-index", "--only-binary=:all:", "--no-cache-dir",
                    "--find-links=wheels",
                    "-r", "connector/requirements-ui.txt"], check=True)
    subprocess.run([*pip, "check"], check=True)
    action = "--tests" if sys.argv[1:] else "--app"
    return subprocess.call([str(python), "-I", "-B", __file__, "--run", action])


if __name__ == "__main__":
    sys.exit(main())
