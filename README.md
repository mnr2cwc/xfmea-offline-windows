# XFMEA 2023 Windows RSDB connector

The connector uses the Python standard library and the installed ReliaSoft 2023 RSDB component. You can run the CLI and core tests directly from source without pip, Java or internet access.

## Windows setup

1. Extract the source ZIP into a writable folder on a local NTFS drive. Use 64-bit Python 3.11 or newer.
2. Double-click **Run Unit Tests.cmd**. Tests simulate the database connection and can run without ReliaSoft. The UI test skips when Streamlit is absent.
3. For database access, use a licensed ReliaSoft 2023 installation and your existing login. Windows must permit the included worker to run in 32-bit Windows PowerShell. For a custom installation, set XFMEA_API_DIR to the trusted folder containing RSDB.DLL and RSOfficeDataStructures.DLL.

## Working with test files

Use closed, standalone `.rsr23` test copies with the Standard FMEA profile and ungrouped effects before causes. Keep production and shared databases out of this experimental workflow. In-place saves change the selected file. Use the copy workflow for initial verification.

To list projects from the repository root without installing the UI, run this command in PowerShell.

```powershell
python -B .\connector\xfmea_tester.py .\RSDatabase1.rsr23 --list-projects
```

The core Python connector uses the standard library. See the [API guide](connector/API.md) and [Windows verification steps](connector/README.md). Live Windows validation of the full workflow remains pending.

## Developer reference

- [Architecture guide](docs/architecture.md) traces a Python edit through validation, the Windows worker and file publication.
- [Decision log](docs/decisions.md) records design choices, tradeoffs and the evidence behind them.
- [Knowledge graph](docs/knowledge_graph.json) connects record types, database columns, code and tests. Run `python tools/knowledge_graph.py --show Cause` to explore one topic or `python tools/knowledge_graph.py --check` to check the saved graph against the source.

## Optional Streamlit interface

The launchers use `.venv-rsdb` if present and never install packages automatically. To set up the interface on an internet-connected Windows machine, run these commands from the repository root.

```powershell
py -3.12 -m venv .venv-rsdb
.\.venv-rsdb\Scripts\python.exe -m pip install -r connector\requirements-ui.txt
```

For offline installation, prepare the wheels on a connected Windows x64 computer with Python 3.12.

```powershell
py -3.12 -m pip download --only-binary=:all: -d wheels -r connector\requirements-ui.txt
```

Copy the resulting `wheels` folder to the repository root on the offline computer, or extract the separate UI wheels ZIP there. Use the following commands on that computer.

```powershell
py -3.12 -m venv .venv-rsdb
.\.venv-rsdb\Scripts\python.exe -m pip install --no-index --find-links=wheels -r connector\requirements-ui.txt
```

Double-click **Start XFMEA.cmd** to launch the interface. **Run Unit Tests.cmd** now includes the UI test.
