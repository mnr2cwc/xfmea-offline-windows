"""Offline Windows launcher. Run the source in this checkout with local wheels."""
import os
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "connector"


def run(action):
    sys.path.insert(0, str(SOURCE))
    os.environ["XFMEA_BACKEND"] = "offline"
    os.environ["XFMEA_JARS"] = str(ROOT / "jars")
    from xfmea_jet import classpath
    classpath()
    if action == "--tests":
        suite = unittest.defaultTestLoader.discover(str(SOURCE))
        if not suite.countTestCases():
            raise SystemExit("No tests discovered.")
        result = unittest.TextTestRunner(verbosity=2).run(suite)
        return int(not result.wasSuccessful() or bool(result.skipped))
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
    python = ROOT / ".venv" / "Scripts" / "python.exe"
    if not python.is_file():
        subprocess.run([sys.executable, "-I", "-m", "venv", ".venv"], check=True)
    pip = [str(python), "-I", "-m", "pip", "--isolated", "--disable-pip-version-check"]
    subprocess.run([*pip, "install", "--no-index", "--only-binary=:all:", "--no-cache-dir",
                    "--find-links=wheels", "-r", "connector/requirements-write.txt",
                    "-r", "connector/requirements-ui.txt"], check=True)
    subprocess.run([*pip, "check"], check=True)
    action = "--tests" if sys.argv[1:] else "--app"
    return subprocess.call([str(python), "-I", "-B", __file__, "--run", action])


if __name__ == "__main__":
    sys.exit(main())
