# XFMEA offline connector for Windows

This standalone edition of connector 0.3.2 reads closed XFMEA 2023 Standard FMEA files and edits new copies. It includes the Python source, unit and integration tests, two sample databases, Windows wheels, a private Java runtime and Jackcess libraries.

## Start on a Windows x64 computer

1. Install **64-bit Python 3.12** with pip and venv. Clone the repository or extract the entire ZIP to a short, writable local path such as `C:\XFMEA`.
2. Close the sample files in XFMEA. Double-click **Run Unit Tests.cmd**. The first run creates `.venv` and installs dependencies from `wheels`. Expect 94 tests and `OK`. The launcher treats skipped tests as incomplete.
3. Double-click **Start XFMEA.cmd**. Leave the terminal open while the local browser app runs. The sample opens in offline mode. Click **Run checks** to exercise the copy workflow. Press Ctrl+C in the terminal to stop the app.

The two launchers work without a package server, system Java, Microsoft Access or a ReliaSoft installation. Python itself is a prerequisite. They run the current source in `connector`. Restart the app after editing the code.

## Use from Python

After the first setup, run the following PowerShell commands from the repository root to create and verify a new sample copy.

```powershell
$env:XFMEA_BACKEND = "offline"
$env:XFMEA_JARS = (Resolve-Path .\jars).Path
.\.venv\Scripts\python.exe .\connector\verify_copy.py
```

Use `xfmea.read_project(path, project_id)` for snapshots and `xfmea.edit_project_copy(source, output, project_id=1, user_id=1)` for the sample. Choose an unused output name on a local filesystem supporting hard links, such as NTFS. The editor verifies changes before publishing. An unchanged import produces no output. See the [typed API](connector/API.md) for record methods.

## Scope and testing

- Use authorized, closed, standalone test copies with ungrouped effects before causes. Keep shared and production databases out of this workflow. Offline user IDs are attribution only. The connector does not authenticate with XFMEA or reproduce every audit, permission or risk recalculation rule.
- Tests run on temporary copies and simulated Windows sessions. They do not validate the live ReliaSoft application. The main sample is `RSDatabase1.rsr23`. The explorer uses `RSDatabase1-Phase3.rsr23`.
- The optional live integration remains in the source for compatibility. Direct `open_project`, `list_projects` and the interactive `xfmea_tester` require licensed ReliaSoft 2023 and Windows PowerShell. Set `XFMEA_BACKEND=rsdb` for live reads and copy edits from Python on Windows. The root launchers always select offline mode.
- Keep `wheels` and `jars` in the checkout for disconnected use. The wheels target CPython 3.12 on Windows x64. The JAR checksums are verified on startup. The tracked samples are fixtures. Other database files and generated environments are ignored by Git.
