@echo off
setlocal DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
echo XFMEA 2023 acceptance tests - keep RSDatabase1.rsr23 closed.
python -B -u -c "header,body=open('testing.cmd', encoding='utf-8').read().split(chr(10)+'# Python runner begins'+chr(10),1); exec(compile(chr(10)*(header.count(chr(10))+2)+body, 'testing.cmd', 'exec'))"
set "result=%errorlevel%"
if not "%result%"=="0" echo Tests did not complete successfully. Review the errors above.
popd
if /i not "%~1"=="--no-pause" pause
exit /b %result%

# Python runner begins
import hashlib
import shutil
import unittest
import sys
import tempfile
import traceback
from pathlib import Path

if sys.version_info < (3, 11) or sys.maxsize <= 2**32:
    sys.exit("Use 64-bit Python 3.11 or newer.")
root = Path.cwd()
source = root / "RSDatabase1.rsr23"
if not source.is_file() or not (root / "offline.py").is_file():
    sys.exit("Place testing.cmd in the repository root beside offline.py and RSDatabase1.rsr23.")
folder = Path(tempfile.mkdtemp(prefix="XFMEA-tests-", dir=root))
print("Results folder:", folder)
log = (folder / "testing.log").open("w", encoding="utf-8", buffering=1)

class Tee:
    def write(self, text):
        log.write(text)
        return sys.__stdout__.write(text)

    def flush(self):
        log.flush()
        sys.__stdout__.flush()

sys.stdout = sys.stderr = Tee()
sys.path.insert(0, str(root / "connector"))

def digest():
    with source.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

def run():
    print("Python", sys.version, sys.executable)
    print("Results folder:", folder)
    print("\n[1/7] Unit tests including the Streamlit UI")
    try:
        import streamlit
        from streamlit.testing.v1 import AppTest
    except ImportError as exc:
        raise RuntimeError(
            "Streamlit testing is required. Activate the Python environment "
            "with connector/requirements-ui.txt installed and run testing.cmd again."
        ) from exc
    print("Streamlit", streamlit.__version__)
    suite = unittest.defaultTestLoader.discover(str(root / "connector"))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.testsRun or not result.wasSuccessful() or result.skipped:
        raise RuntimeError("All tests must run and pass, including Streamlit. See results above.")
    if sys.platform != "win32":
        raise RuntimeError("Live tests require Windows and installed ReliaSoft 2023.")
    import xfmea
    import connector_checks
    import verify_copy, verify_hierarchy, verify_structure, verify_keys

    sample = folder / "sample.rsr23"
    shutil.copyfile(source, sample)
    print("\n[2/7] Project discovery and edit access")
    projects = xfmea.list_projects(sample)
    for project in projects:
        print(project)
    if not any(p["id"] == 1 and p["editable"] for p in projects):
        raise RuntimeError("Sample project 1 is missing or cannot be edited.")

    for step, (name, verify) in enumerate([
        ("copy", verify_copy.save_copy), ("hierarchy", verify_hierarchy.verify),
        ("structure", verify_structure.verify), ("keys", verify_keys.verify)
    ], 3):
        output = folder / (name + ".rsr23")
        print(f"\n[{step}/7] Verifying {name}")
        print("Passed", verify(sample, output), output)

    print("\n[7/7] Six connector checks")
    snapshot = connector_checks.load_snapshot(connector_checks.Source(sample, 1))
    checks = connector_checks.run_checks(snapshot)
    for check in checks:
        print(check.state, check.title, "-", check.detail)
    if len(checks) != 6 or any(c.state != "Passed" for c in checks):
        raise RuntimeError("Connector checks incomplete or failed.")

before = digest()
print("Original SHA-256", before)
try:
    try:
        run()
    finally:
        if digest() != before:
            raise RuntimeError("Original sample changed. Inspect it before retrying.")
        print("Original sample unchanged.")
except (Exception, KeyboardInterrupt):
    traceback.print_exc()
    sys.exit(1)
print("\nAll automated checks passed, including Streamlit.")
print("Manual review in XFMEA 2023: open hierarchy.rsr23 and structure.rsr23")
print("from", folder)
print("Check the pump tree, edit, save and reopen. Stop on repair or conversion prompts.")
