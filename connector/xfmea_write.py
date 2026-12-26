"""Repository validation and no-overwrite staging for RSDB."""
from contextlib import contextmanager
import hashlib
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory


def _one(db, table, key, value):
    matches = [r for r in db.getTable(table) if r.get(key) == value]
    if len(matches) != 1:
        raise LookupError(f"Expected one {table} row with {key}={value}")
    return matches[0]


_HISTORY = ("fmChangeLog", "fmChangeLogChange", "fmChangeLogRevision",
            "fmChangeLogRevisionReview", "rsProjectHistory", "rsProjectHistoryLog",
            "rsValueHistory")


def _check_project(db, project_id):
    for name in _HISTORY:
        if db.getTable(name).getRowCount():
            raise ValueError(f"Test copies with {name} records are unsupported")
    project = _one(db, "rsProject", "ProjectID", project_id)
    if any(project.get(k) for k in ("PropertiesLockedUserID", "ManualLockedUserID",
                                    "CheckOutUserID", "IsDeleted")):
        raise ValueError("Project locked, checked out or deleted")
    return project


def _digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").digest()


@contextmanager
def _stage_copy(source, output):
    source = Path(source).resolve(strict=True)
    output = Path(output).absolute()
    if any(p.suffix.lower() != ".rsr23" for p in (source, output)):
        raise ValueError("Source and output must be .rsr23 files")
    if os.path.lexists(output):
        raise FileExistsError(output)
    original = _digest(source)
    with TemporaryDirectory(dir=output.parent) as work:
        staged = Path(work) / "edit.rsr23"
        shutil.copyfile(source, staged)
        if _digest(staged) != original:
            raise RuntimeError("Source changed during copy")
        yield staged
        if _digest(source) != original:
            raise RuntimeError("Source changed during edit")
        # Atomic, no-clobber publication. The staging name is removed on exit.
        os.link(staged, output)
