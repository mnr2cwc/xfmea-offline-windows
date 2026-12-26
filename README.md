# XFMEA 2023 Windows RSDB connector

All database operations use the installed ReliaSoft 2023 RSDB component and your ReliaSoft login. Offline installation covers the Python packages for the local Streamlit interface and its tests. No Java runtime, JDK, or Jackcess is required.

## Windows setup

1. Extract the ZIP into a new writable folder on a local NTFS drive. Install Windows x64 Python 3.12 with pip and venv.
2. Double-click **Run Unit Tests.cmd**. The tests simulate the database connection and can run without ReliaSoft.
3. For database access, use a licensed ReliaSoft 2023 installation. Your Windows policy must permit the included worker to run in 32-bit Windows PowerShell.
4. Double-click **Start XFMEA.cmd**. If prompted, select the trusted installation folder containing RSDB.DLL and RSOfficeDataStructures.DLL. You can also set the XFMEA_API_DIR environment variable to that folder.

Both launchers create or reuse `.venv-rsdb` and install dependencies from `wheels` with the package index disabled. Python and ReliaSoft are separate prerequisites.

## Working with test files

Use closed, standalone `.rsr23` test copies with the Standard FMEA profile and ungrouped effects before causes. Keep production and shared databases out of this experimental workflow. In-place saves change the selected file. Use the copy workflow for initial verification.

To list projects from the repository root without installing the UI, run this command in PowerShell.

```powershell
python -B .\connector\xfmea_tester.py .\RSDatabase1.rsr23 --list-projects
```

The core Python connector uses the standard library. See the [API guide](connector/API.md) and [Windows verification steps](connector/README.md). Live Windows validation of the full workflow remains pending.
