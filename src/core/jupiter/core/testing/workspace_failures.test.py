"""Tests for the stand-in that fails for one workspace."""

import pytest
from jupiter.core.testing.workspace_failures import FailsForOneWorkspace
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId


async def test_it_fails_for_its_workspace_and_does_the_others(world: World) -> None:
    """Wherever the workspace is among the arguments."""
    workspace = await world.workspace()
    fails = FailsForOneWorkspace(workspace.ref_id)
    others = FailsForOneWorkspace(EntityId("999"))

    with pytest.raises(RuntimeError, match="Bad data"):
        await fails(ports=None).do_it(None, workspace)
    await others().do_it(workspace=workspace)

    assert fails.done == []
    assert others.done == [workspace.ref_id]
