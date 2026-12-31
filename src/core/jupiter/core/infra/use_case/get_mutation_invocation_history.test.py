"""Tests for the history of the mutations a user ran."""

import pytest
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.infra.testing.builders import a_todo_renamed, mutations_of
from jupiter.core.testing.world import World
from jupiter.framework.errors import InputValidationError


async def test_a_user_sees_what_they_ran(world: World) -> None:
    """Newest first, with who ran it and with what."""
    await a_todo_renamed(world)

    history = await mutations_of(world)

    names = [e.mutation_name for e in history.entries]
    assert names[:2] == ["TodoTaskUpdateUseCase", "TodoTaskCreateUseCase"], names
    assert history.total_cnt == len(history.entries)
    assert history.page_size == 20
    update = history.entries[0]
    assert update.user_ref_id == world.user_ref_id
    assert update.result == "success"
    assert update.error_str is None
    assert "Buy bread" in update.args_str
    assert [u.ref_id for u in history.users] == [world.user_ref_id]


async def test_a_user_does_not_see_what_others_ran(world: World) -> None:
    """Their history is of their own mutations."""
    bob = await another_user(world, "Bob")
    await a_todo_renamed(world, as_user=bob)
    before = (await mutations_of(world)).total_cnt

    await a_todo_renamed(world)

    adas = await mutations_of(world)
    bobs = await mutations_of(world, as_user=bob)
    assert adas.total_cnt == before + 2
    assert {e.user_ref_id for e in adas.entries} == {world.user_ref_id}
    assert {e.user_ref_id for e in bobs.entries} == {bob}


async def test_history_comes_a_page_at_a_time(world: World) -> None:
    """From an offset, at most a limit of entries."""
    await a_todo_renamed(world)
    everything = await mutations_of(world)

    page = await mutations_of(world, offset=1, limit=1)

    assert [e.mutation_id for e in page.entries] == [everything.entries[1].mutation_id]
    assert page.total_cnt == everything.total_cnt


@pytest.mark.parametrize(("offset", "limit"), [(-1, None), (None, -1), (None, 101)])
async def test_a_page_out_of_bounds_is_refused(
    world: World, offset: int | None, limit: int | None
) -> None:
    """An offset below zero, a limit at or below zero or above the most."""
    with pytest.raises(InputValidationError):
        await mutations_of(world, offset=offset, limit=limit)
