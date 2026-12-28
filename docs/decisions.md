# XFMEA connector decision log

This retrospective covers the Windows connector through commit `a802f2b` on 2026-12-26. All entries below describe the behavior at that revision. **Recorded** identifies a choice stated in Git history or project documentation. **Inferred** marks a plausible explanation of the tradeoff where the original author's reasoning was unavailable. The [architecture guide](architecture.md) traces the runtime paths.

## D1 Use the installed Windows RSDB component

**Recorded** in `e53e083` on 2026-12-26. The Windows edition removed the standalone backend and uses the installed ReliaSoft 2023 libraries exclusively. A 64-bit Python client starts a persistent 32-bit Windows PowerShell worker. The worker uses the connected user's identity.

**Rationale, inferred.** One backend gives both Python interfaces the same access checks and transaction behavior. The process boundary lets Python stay 64-bit while the worker loads the 32-bit component. The cost is a Windows installation requirement and a transport boundary where a write can lose its acknowledgement.

**Evidence.** [Backend factories](../connector/xfmea/backends/__init__.py), [bridge](../connector/xfmea_rsdb/bridge.py), [worker](../connector/xfmea_rsdb/worker.ps1) and [no-fallback test](../connector/test_windows_rsdb.py). SQLite appears in tests as a substitute connection. Setting `XFMEA_BACKEND=offline` does not switch the runtime.

## D2 Keep the core independent of the UI

**Recorded** in `a802f2b` on 2026-12-26. The initial standalone bundle in `9ce26ed` shipped dependencies. The current source tree omits wheels. The CLI and core tests run from source with the Python standard library. Streamlit remains optional.

**Rationale, inferred.** Separating distribution of UI packages lets users test the core on a disconnected machine without preparing a UI environment. Offline UI users must obtain compatible wheels separately. The UI test can skip when Streamlit is absent.

**Evidence.** [Launcher](../offline.py), [package metadata](../connector/pyproject.toml) and [offline setup](../README.md#optional-streamlit-interface).

## D3 Separate snapshots, copy publication and in-place saves

**Recorded** in the [saving contract](../connector/API.md#entry-points-and-saving). Reads use temporary snapshots. Copy sessions commit privately and publish a new file only after a successful exit with saved changes. In-place saves require explicit commits.

**Rationale from source comments.** RSDB can maintain connection metadata even during reads. The snapshot keeps that activity off the source. Staging under the output directory allows atomic publication by hard link without overwriting a destination. The source digest is checked during staging and again before publication.

**Consequence.** Copy mode requires space for a working file and a filesystem supporting hard links. A failed close can prevent publication even after a private commit. Prior in-place commits survive a later exception.

**Evidence.** [_working_file and session](../connector/xfmea_rsdb/__init__.py), [_stage_copy](../connector/xfmea_write.py) and [failed-close and changed-source tests](../connector/test_rsdb_session.py).

## D4 Verify commits and never replay an uncertain write

**Recorded** in [error handling](../connector/API.md#error-handling) and the [bridge](../connector/xfmea_rsdb/bridge.py). Check raw rows when starting a transaction. Verify the projected records, relevant guards, scales and allocated counters before commit. Reload after confirmation and compare records and counters again.

**Rationale from source comments.** The public view omits dependency fields. A stale edit could overwrite a newer value or delete a newly linked record. A missing reply also leaves the outcome of a commit uncertain.

**Consequence.** Verification costs additional reads. A failed pre-commit check requires rollback. Missing commit confirmation raises `CommitUnknownError`. A confirmed commit followed by failed verification raises `CommitVerificationError`. Both close the session. Inspect any in-place target before retrying.

**Evidence.** [_Store.begin](../connector/xfmea/backends/rsdb.py), [ProjectSession.commit](../connector/xfmea_rsdb/__init__.py) and [commit failure tests](../connector/test_xfmea_api.py).

## D5 Keep import identity separate from database identity

**Recorded** in the [key matching guide](../connector/README.md#match-records-by-configurable-keys). Callers choose exact keys from editable fields, optionally scoped to a parent. Matching creates no database indexes. `change_key` preserves the record ID. Typed handles expire on rollback or close.

**Rationale, inferred.** Importers can use their own identifiers without changing a ReliaSoft schema. A part number may be unique within an assembly and ambiguous across the project. A stale handle could point at a different record if rollback frees its ID.

**Consequence.** Pick the same scope on repeat imports. An unfamiliar key can create a second record. Direct adds and updates provide no uniqueness guarantee. Reacquire handles after rollback.

**Evidence.** [ProjectView](../connector/xfmea/services/view.py), [KeyedEditor](../connector/xfmea/services/editor.py) and [scope, collision and ID reuse tests](../connector/test_xfmea_api.py).

## D6 Require explicit deletion of an unreferenced leaf

**Recorded** in the [structural editing guide](../connector/README.md#move-reorder-and-remove-records). Missing import keys generate a review list. Deletion requires an explicit request, known dependency checks and Windows delete permission.

**Rationale from the guide and source comments.** Missing keys cannot establish ownership. Jet can silently cascade some relationships. Generic reference IDs can also be ambiguous, so the connector blocks potentially unsafe operations conservatively.

**Consequence.** Even an empty attached analysis blocks item deletion. A preview reports known dependencies only. The editor checks again inside the transaction, and permission can still prevent deletion.

**Evidence.** [Reference lists](../connector/xfmea/services/hierarchy.py), [Editor._delete](../connector/xfmea/services/editor.py) and [cascade and transaction recheck tests](../connector/test_rsdb_session.py).

## Adding a decision

Append a dated entry with a stable ID, the choice, the constraint that motivated it, alternatives actually considered, consequences and evidence. Link any superseded entry in both directions. Label unresolved questions explicitly. Live Windows acceptance, full XFMEA permission and history behavior, and automatic risk recomputation remain outside the evidence provided by the simulated tests.
