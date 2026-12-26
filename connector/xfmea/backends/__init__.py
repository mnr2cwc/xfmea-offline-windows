"""Windows RSDB entry points for the dictionary and typed interfaces."""
from contextlib import contextmanager

from ..services.schema import _positive


def open_project(path, project_id, *, output=None, in_place=False):
    """Windows session. In-place edits require explicit commit. Copies save on clean exit."""
    from xfmea_rsdb import session
    return session(path, project_id, output=output, in_place=in_place)


def read_project(path, project_id):
    """Return records indexed by type and ID, with explicit parent_id links."""
    with open_project(path, project_id) as project:
        return project.records()


def list_projects(path):
    """List readable projects and their edit eligibility under the Windows login."""
    from xfmea_rsdb import discover
    return discover(path)


class _NoChanges(Exception):
    pass


@contextmanager
def edit_project_copy(source, output, *, project_id, user_id=None):
    """Publish a new file only when all requested changes pass independent read-back."""
    if output is None:
        raise ValueError("Supply a new output path")
    with open_project(source, project_id, output=output) as project:
        if user_id is not None and _positive(user_id) != project.user_id:
            raise ValueError("user_id does not match the authenticated user")
        yield project
