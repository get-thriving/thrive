"""Tests for loading the current working memory."""

import pytest
from jupiter.core.apps.working_mem.testing.builders import the_working_mem
from jupiter.core.apps.working_mem.use_case.load_current import (
    WorkingMemLoadCurrentArgs,
    WorkingMemLoadCurrentUseCase,
)
from jupiter.core.common.sub.notes.testing.builders import working_mem_note_of
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.use_case import UnavailableForContextError


async def test_the_working_mem_is_loaded_with_its_note(world: World) -> None:
    """The note is its body. It cannot be published, so there is no publishing."""
    result = await world.execute(
        WorkingMemLoadCurrentUseCase, WorkingMemLoadCurrentArgs()
    )

    assert result.entry.working_mem == await the_working_mem(world)
    assert result.entry.note == await working_mem_note_of(world)
    assert result.entry.publish_entity is None


async def test_it_is_not_there_without_the_feature(world: World) -> None:
    """A workspace that turned it off has none to load."""
    await world.set_workspace_feature(WorkspaceFeature.WORKING_MEM, False)

    with pytest.raises(UnavailableForContextError):
        await world.execute(WorkingMemLoadCurrentUseCase, WorkingMemLoadCurrentArgs())
