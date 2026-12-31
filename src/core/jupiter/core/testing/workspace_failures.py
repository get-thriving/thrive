"""A stand-in for the service a do-all cron runs for each workspace. See ADR 0027."""

from typing import Any

from jupiter.core.workspaces.root import Workspace
from jupiter.framework.base.entity_id import EntityId


class FailsForOneWorkspace:
    """Fails for one workspace, as a service would on its bad data, and does the rest.

    Patch it in for the service class the cron builds: it takes whatever that
    one does, and finds the workspace among the arguments of `do_it`.
    """

    failing: EntityId
    done: list[EntityId]

    def __init__(self, failing: EntityId) -> None:
        """Constructor."""
        self.failing = failing
        self.done = []

    def __call__(self, *_args: Any, **_kwargs: Any) -> "FailsForOneWorkspace":
        """Built by the cron like the service it stands for."""
        return self

    async def do_it(self, *args: Any, **kwargs: Any) -> None:
        """Run for a workspace, or fail for the one it fails for."""
        (workspace,) = [
            a for a in [*args, *kwargs.values()] if isinstance(a, Workspace)
        ]
        if workspace.ref_id == self.failing:
            raise RuntimeError(f"Bad data in workspace {workspace.ref_id}")
        self.done.append(workspace.ref_id)
