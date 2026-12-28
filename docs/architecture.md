# How the XFMEA connector works

The connector gives Python callers a project tree over a closed, standalone XFMEA 2023 test file. Python owns record identity, validation and the edit plan. A 32-bit Windows PowerShell worker owns the installed ReliaSoft connection and its transaction. The **working file** determines where a committed change can survive.

Use the [API guide](../connector/API.md) for calling conventions, the [decision log](decisions.md) for tradeoffs and the [Windows checks](../connector/README.md#scope-and-verification) for acceptance testing. Live verification of the persistent worker and committed files remains pending. Keep production and shared repositories outside this experimental workflow.

## Find the right code

| Question | Start here | Graph lookup |
| --- | --- | --- |
| Why does an import match the wrong branch? | [Collection scope](../connector/xfmea/models.py) → [ProjectView._scope and find_by_key](../connector/xfmea/services/view.py) → [KeyedEditor.upsert](../connector/xfmea/services/editor.py) | `KeyedEditor` |
| Which fields belong to a cause? | [Schema mappings](../connector/xfmea/services/schema.py) → [typed models](../connector/xfmea/models.py) → [read projections](../connector/xfmea_standard.py) | `Cause`, `fmCause` |
| Why was a move or deletion blocked? | [Editor._move and _delete](../connector/xfmea/services/editor.py) → [blockers and placement](../connector/xfmea/services/hierarchy.py) | `Hierarchy` |
| Why did a save produce no output? | [session and ProjectSession.commit](../connector/xfmea_rsdb/__init__.py) → [connect](../connector/xfmea_rsdb/bridge.py) → [_stage_copy](../connector/xfmea_write.py) | `ProjectSession`, `Staging` |
| Why can I read a project but not edit it? | [Worker access checks](../connector/xfmea_rsdb/worker.ps1) → [discover](../connector/xfmea_rsdb/__init__.py) → [Editor initialization](../connector/xfmea/services/editor.py) | `Worker`, `Editor` |

## Runtime boundaries

```mermaid
flowchart TD
    App[Python application] --> Typed[xfmea typed API]
    UI[Streamlit and connector_checks] --> Typed
    CLI[xfmea_tester] --> Legacy[xfmea_project dictionary API]
    Typed --> B[xfmea.backends factories]
    Legacy --> B
    B --> S[xfmea_rsdb.session]
    S --> File[Snapshot, staged copy or original]
    S --> P[ProjectSession]
    P --> Q[ProjectView and KeyedEditor]
    P --> E[Editor for writable sessions]
    E --> H[Hierarchy checks]
    E --> DB[_Store]
    P --> DB
    DB --> A[Schema assembly]
    DB --> Pipe[Bridge]
    P --> Pipe
    Pipe -->|stdin and stdout| W[32-bit PowerShell worker]
    W --> R[RSConnection]
    R --> File
```

- **Clients.** The [CLI](../connector/xfmea_tester.py) defaults to in-place editing. The [UI](../connector/streamlit_app.py) loads a snapshot and its [checks](../connector/connector_checks.py) exercise temporary copies. The [launcher](../offline.py) imports Streamlit only on the UI path.
- **API.** [Typed factories](../connector/xfmea/session.py) wrap the same [backend entry points](../connector/xfmea/backends/__init__.py) exported by [xfmea_project](../connector/xfmea_project.py). A typed `Project` exposes collections. Its subclass `Session` adds transaction control. `read_project` returns detached data. `edit_project_copy` yields a writable typed `Project` and handles the transaction on exit.
- **State.** One caller uses one live `ProjectSession`. Its `_Store` caches database rows, while `_records` holds assembled dictionaries indexed by kind and ID. Typed records are immutable snapshots. `record.refresh()` takes a new snapshot from the view. `session.refresh()` reads the database and raises on disagreement with the view.
- **Process boundary.** The [bridge](../connector/xfmea_rsdb/bridge.py) sends one JSON request per line. The [worker](../connector/xfmea_rsdb/worker.ps1) replies with `XFMEA ` followed by Base64-encoded UTF-8 JSON. SQL and typed parameters come from [the store](../connector/xfmea/backends/rsdb.py). The worker checks access and executes on one connection. A lost response stops the bridge without replay.

## How a tree emerges from the tables

Within a selected project, identify a record by **(kind, id)**. The same integer can label an item and a function. Import keys are caller-selected field values, independent of these IDs.

| Record | Storage and ID | How the public parent is resolved |
| --- | --- | --- |
| Item | `fmHierarchy.HID` | `ParentID` points to another item, or is null for a root. Only items have `Lvl`. Roots start at 1 and each child adds 1. |
| Function | `fmFunction.FunctionID` | Follow `AnalysisID` to `fmAnalysis.SourceHID` to get the item ID. |
| Failure | `fmFailure.FailureID` | `FunctionID` points to a function. |
| Effect | `fmEffect.EffectID` | `FailureID` points to a failure. |
| Cause | `fmCause.CauseID` | `EffectID` points to an effect. The separate `FailureID` must agree with that effect's parent. |

[_assemble](../connector/xfmea/services/schema.py) selects items by project and other records through that project's type-2 analyses. It checks parent existence, analysis consistency, duplicate IDs and item levels. The editor also checks the corresponding `fmHierarchyAnalysis` row and rejects linked, multiple or locked analyses on an item. Adding the first function creates the analysis and link if needed. Sibling positions use `Indx` within a kind and parent.

**Example change.** Move an effect from failure A to failure B in another analysis. [Editor._move](../connector/xfmea/services/editor.py) plans sibling positions, checks dependencies on the branch and updates the effect's parent. The effect and its causes receive B's analysis ID. Each cause keeps its effect ID and receives B's failure ID. Changing only the effect would leave children inconsistent on reload. See `test_move_each_analysis_record_and_its_children` in [the session tests](../connector/test_rsdb_session.py).

## From upsert to disk

1. A collection supplies its scope. `project.items` searches the entire project, `project.roots` searches roots, and `pump.functions` searches one item's functions. Key matching is exact and case-sensitive. Ambiguity raises an error. Unchanged values return `skipped` without starting a write.
2. The editor validates fields and rating scales. On the first write, `_Store.begin` starts a transaction and compares cached scales and selected raw rows with fresh reads. The editor allocates new IDs through `rsNextID`. SQL executes during the edit and queries see pending changes.
3. `ProjectSession.commit` checks assembled records, editor guards, scales and touched counters before requesting commit. After confirmation it reloads on the same connection and compares records and counters again.
4. The context manager closes the worker. Copy publication additionally requires a successful exit and an unchanged source digest. The staging helper creates the destination with a hard link that cannot replace an existing file.

| Mode of `open_project` | File opened by worker | What survives exit |
| --- | --- | --- |
| Default | Temporary snapshot | No changes to the source. |
| `output=path` | Private copy under the destination directory | Clean exit commits pending work and publishes only if a commit saved changes. An escaping exception discards the copy, including earlier private commits. |
| `in_place=True` | Selected file | Explicit commits persist. Pending edits are discarded on exit. RSDB may independently update login metadata. |

**Failure handling.** If `needs_rollback` is true, roll back or leave the context with the error. Reacquire typed handles after rollback because IDs can be reused. A failed rollback or reload invalidates the session. [CommitUnknownError and CommitVerificationError](../connector/xfmea/exceptions.py) distinguish missing confirmation from failed verification after confirmation. Inspect the in-place file before considering a retry. See [the transaction decision](decisions.md#d4-verify-commits-and-never-replay-an-uncertain-write).

## Using and maintaining the graph

Run from the repository root with Python 3.11 or later. These commands use the standard library and local source only.

```sh
python tools/knowledge_graph.py --show Cause
python tools/knowledge_graph.py --show fmAnalysis
python tools/knowledge_graph.py --check
```

The [JSON graph](knowledge_graph.json) describes the connector schema and code, with no customer or sample records. Each node has a unique `id` and a repository-relative `source`. Each directed edge has `source`, `relation` and `target`. Follow `child_of` for public navigation and `joins` for physical column pairs. The Item self-edge describes possible nesting. A cycle in actual item data is invalid. `tested_by` gives a representative test method. Follow `explained_by` to find the decision ID in the log, or run `python tools/knowledge_graph.py --show D4` to see which components handle uncertain commits.

The [generator](../tools/knowledge_graph.py) reads the local models, field mappings, insert defaults, text limit overrides, scale types and SQL projections. `read_columns` covers the connector's SELECT list, not the complete database schema. The editor applies text limits in UTF-16 code units with a default of 4,000. Scale numbers are type IDs, with allowed values supplied by `fmScale` for the project.

When changing behavior, review the manually mapped joins, component links, decision links and test selections in the generator. Run `python tools/knowledge_graph.py --write` and review the JSON diff. `--show` builds from the current checkout. `--check` validates mappings, endpoints, paths and test names and compares the result with the saved graph. It cannot detect every change in meaning. Update this guide and append a decision when a tradeoff changes.

Run `python -B -m unittest discover -s connector` for regression coverage. The [SQLite double](../connector/test_rsdb_session.py) exercises Python SQL and session logic. It cannot establish Windows permissions, Jet behavior or how XFMEA displays or recalculates saved data.
