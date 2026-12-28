"""Build or query the connector map without opening a database or loading the UI."""
import argparse
import ast
from dataclasses import fields
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs/knowledge_graph.json"
sys.path.insert(0, str(ROOT / "connector"))

from xfmea.backends.rsdb import _COLS
from xfmea.models import _MODELS
from xfmea.services.schema import _DEFAULTS, _FIELDS, _LIMITS, _SCALES, _TABLES


def build():
    nodes = {}
    edges = []

    def node(name, node_type, path, *, folder="connector", **data):
        if name in nodes:
            raise ValueError(f"Duplicate node {name}")
        nodes[name] = dict(id=name, type=node_type, source=f"{folder}/{path}", **data)

    def link(source, relation, target, **data):
        edges.append(dict(source=source, relation=relation, target=target, **data))

    # Projections describe reads. Inserts also use columns outside these projections.
    for table, columns in _COLS.items():
        node(table, "table", "xfmea/backends/rsdb.py", read_columns=columns.split())

    def join(table, column, target, key):
        for name, field in ((table, column), (target, key)):
            if field not in nodes[name]["read_columns"]:
                raise ValueError(f"Unknown join column {name}.{field}")
        link(table, "joins", target, column=column, target_column=key)

    node("Project", "domain", "xfmea/backends/rsdb.py", primary_key="ProjectID")
    node("Analysis", "domain", "xfmea/services/schema.py", primary_key="AnalysisID",
         filter={"AnalysisType": 2})
    link("Project", "stored_in", "rsProject")
    link("Analysis", "stored_in", "fmAnalysis")
    link("Analysis", "belongs_to", "Project")
    link("Analysis", "has_source", "Item")
    link("Item", "belongs_to", "Project")
    for table in ("fmHierarchy", "fmAnalysis", "fmHierarchyAnalysis", "fmScale"):
        join(table, "ProjectID", "rsProject", "ProjectID")
    join("fmAnalysis", "SourceHID", "fmHierarchy", "HID")
    join("fmHierarchyAnalysis", "HID", "fmHierarchy", "HID")
    join("fmHierarchyAnalysis", "AnalysisID", "fmAnalysis", "AnalysisID")
    join("fmEffectGrouped", "EffectID", "fmEffect", "EffectID")
    join("fmCause", "FailureID", "fmFailure", "FailureID")
    link("Cause", "references", "Failure", rule="Must match the parent effect's failure.")

    for kind, (table, key, parent, foreign) in _TABLES.items():
        model = _MODELS[kind]
        name = model.__name__
        editable = _FIELDS[kind]
        structural = dict(id=key, position="Indx", parent_id=foreign)
        if kind == "item":
            structural["level"] = "Lvl"
        else:
            structural["analysis_id"] = "AnalysisID"
            link(name, "belongs_to", "Analysis")
            join(table, "AnalysisID", "fmAnalysis", "AnalysisID")
        if kind == "cause":
            structural["failure_id"] = "FailureID"
        if kind == "function":
            # _assemble resolves this parent through the analysis, unlike direct parents.
            del structural["parent_id"]
            link(name, "child_of", "Item", optional=False, via=[f"{table}.{foreign}",
                 "fmAnalysis.AnalysisID", "fmAnalysis.SourceHID", "fmHierarchy.HID"])
        else:
            parent_kind = parent or "item"
            parent_table, parent_key, *_ = _TABLES[parent_kind]
            link(name, "child_of", _MODELS[parent_kind].__name__, optional=kind == "item")
            join(table, foreign, parent_table, parent_key)

        missing = (set(editable.values()) | set(structural.values())) - set(_COLS[table].split())
        if missing:
            raise ValueError(f"{table} does not project {missing}")
        model_fields = {f.name for f in fields(model)} - {"_ctx", "action"}
        if model_fields != set(editable) | set(structural) | {"parent_id"}:
            raise ValueError(f"Review {name} model fields and graph mappings")
        ratings = {field: _SCALES[field.removeprefix("revised_")] for field in editable
                   if field.removeprefix("revised_") in _SCALES}
        node(name, "record", "xfmea/services/schema.py", kind=kind, table=table,
             primary_key=key, editable_columns=editable, direct_structural_columns=structural,
             insert_defaults=_DEFAULTS[kind], rating_scale_types=ratings,
             text_limit_overrides={k: v for k, v in _LIMITS.items() if k in editable})
        link(name, "stored_in", table)
        link(name, "represented_by", "Models", symbol=name)
        link(name, "assembled_by", "Assembly")
        link(name, "edited_by", "Editor")
        if ratings:
            link(name, "uses_scale", "fmScale")

    # Curated responsibilities and paths through the code. Keep these selective.
    for name, path, purpose in [
        ("CLI", "xfmea_tester.py", "Interactive tester, in-place unless opened read-only"),
        ("Streamlit", "streamlit_app.py", "Optional snapshot browser and checks"),
        ("Checks", "connector_checks.py", "Check copies and verify source integrity"),
        ("Legacy", "xfmea_project.py", "Dictionary API exports"),
        ("TypedAPI", "xfmea/session.py", "Factories, typed Session and handle lifetime"),
        ("TypedProject", "xfmea/project.py", "Typed Project collections and queries"),
        ("Models", "xfmea/models.py", "Immutable records, scoped collections and context"),
        ("Backends", "xfmea/backends/__init__.py", "Shared Windows factories"),
        ("ProjectSession", "xfmea_rsdb/__init__.py", "ProjectSession, verification and working files"),
        ("Staging", "xfmea_write.py", "Digest checks and no-overwrite copy publication"),
        ("Queries", "xfmea/services/view.py", "ProjectView traversal, key scopes and matching"),
        ("KeyedEditor", "xfmea/services/editor.py", "KeyedEditor.upsert and change_key"),
        ("Editor", "xfmea/services/editor.py", "Validate and apply record changes"),
        ("Hierarchy", "xfmea/services/hierarchy.py", "Dependency blockers and sibling placement"),
        ("Assembly", "xfmea/services/schema.py", "_assemble resolves and validates parents"),
        ("Store", "xfmea/backends/rsdb.py", "_Store caches rows and binds SQL parameters"),
        ("Bridge", "xfmea_rsdb/bridge.py", "Launch worker and exchange private pipe messages"),
        ("Worker", "xfmea_rsdb/worker.ps1", "Check permissions and execute SQL on RSConnection"),
    ]:
        node(name, "component", path, purpose=purpose)
    for source, relation, targets in [
        ("CLI", "uses", ["Legacy"]),
        ("Streamlit", "uses", ["Checks", "TypedAPI"]),
        ("Checks", "uses", ["TypedAPI"]),
        ("Legacy", "exports_from", ["Backends"]),
        ("TypedAPI", "wraps", ["Backends"]),
        ("TypedAPI", "exposes", ["TypedProject"]),
        ("TypedProject", "uses", ["Models"]),
        ("Models", "delegates_to", ["Queries", "ProjectSession"]),
        ("Backends", "opens", ["ProjectSession"]),
        ("ProjectSession", "uses", ["Staging", "Editor", "Store", "Bridge"]),
        ("ProjectSession", "inherits_operations_from", ["KeyedEditor", "Queries"]),
        ("KeyedEditor", "matches_with", ["Queries"]),
        ("KeyedEditor", "writes_through", ["Editor"]),
        ("Editor", "uses", ["Hierarchy", "Store", "fmScale", "rsUser"]),
        ("Editor", "checks_links_in", ["fmHierarchyAnalysis", "fmEffectGrouped"]),
        ("Editor", "allocates_with", ["rsNextID"]),
        ("Editor", "creates_on_demand", ["Analysis"]),
        ("Store", "uses", ["Assembly", "Bridge"]),
        ("Bridge", "launches", ["Worker"]),
    ]:
        for target in targets:
            link(source, relation, target)

    # Keep the rationale in one place. Link the decisions by their stable IDs.
    decisions = (ROOT / "docs/decisions.md").read_text(encoding="utf-8")
    for line in decisions.splitlines():
        if line.startswith("## D") and line.split()[1][1:].isdigit():
            _, decision, title = line.split(maxsplit=2)
            node(decision, "decision", "decisions.md", folder="docs", title=title)
    for decision, topics in {
        "D1": ["Backends", "Bridge", "Worker"],
        "D2": ["Streamlit", "CLI"],
        "D3": ["ProjectSession", "Staging"],
        "D4": ["ProjectSession", "Store", "Bridge"],
        "D5": ["KeyedEditor", "Queries", "Models"],
        "D6": ["Hierarchy", "Editor", "Worker"],
    }.items():
        for topic in topics:
            link(topic, "explained_by", decision)

    # Select regression tests by name without running tests or importing Streamlit.
    for module, examples in {
        "test_rsdb_session": {
            "Item": "corrupt_hierarchy_rejected",
            "Analysis": "update_only_commit_checks_analysis_links_before_saving",
            "Function": "move_each_analysis_record_and_its_children",
            "Effect": "scales_checked_before_write_and_before_commit",
            "Cause": "upsert_all_types_repeated_import_and_rollback",
            "Hierarchy": "recheck_delete_after_transaction_begins",
            "Store": "stale_session_cannot_overwrite_newer_value",
            "Staging": "failed_close_never_publishes_a_commit",
            "ProjectSession": "failed_rollback_cannot_auto_commit_on_exit",
        },
        "test_xfmea_api": {
            "Models": "rollback_reuses_ids_and_expires_handles",
            "KeyedEditor": "matching_scope_and_collisions",
            "TypedAPI": "commit_failure_distinguishes_unconfirmed_and_committed",
        },
        "test_windows_rsdb": {"Backends": "no_fallback_to_standalone_driver"},
        "test_xfmea_tester": {"CLI": "create_hierarchy_edit_save_and_discard"},
        "test_connector_checks": {"Checks": "edit_only_temporary_copies"},
    }.items():
        node(module, "test_module", module + ".py")
        tree = ast.parse((ROOT / nodes[module]["source"]).read_text(encoding="utf-8"))
        methods = {n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
        for topic, example in examples.items():
            method = "test_" + example
            if method not in methods:
                raise ValueError(f"Missing {module}.{method}")
            link(topic, "tested_by", module, method=method)

    for n in nodes.values():
        if not (ROOT / n["source"]).is_file():
            raise ValueError(f"Missing {n['source']}")
    for edge in edges:
        if edge["source"] not in nodes or edge["target"] not in nodes:
            raise ValueError(f"Unresolved edge {edge}")
    return dict(format_version=1, scope="XFMEA 2023 Windows connector, Standard FMEA",
                guide="docs/architecture.md", decisions="docs/decisions.md",
                generator="tools/knowledge_graph.py", nodes=list(nodes.values()), edges=edges)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true", help="regenerate docs/knowledge_graph.json")
    mode.add_argument("--check", action="store_true", help="validate and compare with the saved graph")
    mode.add_argument("--show", metavar="ID", help="print a node and its incoming and outgoing edges")
    args = parser.parse_args()
    graph = build()
    if args.show is not None:
        nodes = {n["id"]: n for n in graph["nodes"]}
        if args.show not in nodes:
            parser.error("Choose one of " + ", ".join(sorted(nodes)))
        print(json.dumps(nodes[args.show], indent=2))
        for edge in graph["edges"]:
            src, dst = edge["source"], edge["target"]
            if args.show in (src, dst):
                other = dst if src == args.show else src
                details = {k: v for k, v in edge.items() if k not in ("source", "relation", "target")}
                print(f"{src} --{edge['relation']}--> {dst}  {nodes[other]['source']}",
                      json.dumps(details) if details else "")
        return
    content = json.dumps(graph, indent=2, allow_nan=False) + "\n"
    if args.write:
        OUTPUT.write_text(content, encoding="utf-8", newline="\n")
    elif not OUTPUT.exists() or OUTPUT.read_text(encoding="utf-8") != content:
        raise SystemExit("Graph missing or stale. Run python tools/knowledge_graph.py --write")
    print(f"{OUTPUT.name} matches source ({len(graph['nodes'])} nodes, {len(graph['edges'])} edges)")


if __name__ == "__main__":
    main()
