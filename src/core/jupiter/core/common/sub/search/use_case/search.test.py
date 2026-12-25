"""Tests for searching everything a user sees in their workspace."""

import pytest
from jupiter.core.common.sub.search.limit import SearchLimit
from jupiter.core.common.sub.search.offset import SearchOffset
from jupiter.core.common.sub.search.query import SearchQuery
from jupiter.core.common.sub.search.testing.builders import (
    a_chore_named,
    index_what_was_queued,
)
from jupiter.core.common.sub.search.use_case.search import SearchArgs, SearchUseCase
from jupiter.core.features import WorkspaceFeature
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World
from jupiter.framework.use_case import UnavailableForContextError


def _args(
    query: str,
    *,
    entity_tags: list[NamedEntityTag] | None = None,
    offset: SearchOffset | None = None,
) -> SearchArgs:
    return SearchArgs(
        query=SearchQuery(query),
        limit=SearchLimit(1),
        include_archived=False,
        filter_entity_tags=entity_tags,
        filter_tag_ref_ids=None,
        filter_contact_ref_ids=None,
        filter_location_ref_ids=None,
        filter_created_time_after=None,
        filter_created_time_before=None,
        filter_last_modified_time_after=None,
        filter_last_modified_time_before=None,
        filter_archived_time_after=None,
        filter_archived_time_before=None,
        offset=offset,
    )


async def test_a_search_finds_what_the_user_sees(world: World) -> None:
    """From the first match, unless told, and when it was searched."""
    for name in ("Books one", "Books two"):
        await a_chore_named(world, name)
    await index_what_was_queued(world)

    first = await world.execute(SearchUseCase, _args("Books"))
    second = await world.execute(SearchUseCase, _args("Books", offset=SearchOffset(1)))

    assert (len(first.matches), first.total_match_count) == (1, 2)
    assert first.search_time == world.time.get_current_date()
    assert sorted(
        str(match.summary.name) for match in first.matches + second.matches
    ) == ["Books one", "Books two"]


async def test_a_search_is_of_the_kinds_asked_for(world: World) -> None:
    """Of those the workspace has."""
    await a_chore_named(world, "Books")
    await index_what_was_queued(world)

    chores = await world.execute(
        SearchUseCase, _args("Books", entity_tags=[NamedEntityTag.CHORE])
    )
    habits = await world.execute(
        SearchUseCase, _args("Books", entity_tags=[NamedEntityTag.HABIT])
    )

    assert chores.total_match_count == 1
    assert habits.total_match_count == 0


async def test_a_search_leaves_out_the_kinds_of_features_turned_off(
    world: World,
) -> None:
    """When no kinds are asked for."""
    await a_chore_named(world, "Books")
    await index_what_was_queued(world)
    await world.set_workspace_feature(WorkspaceFeature.CHORES, False)

    result = await world.execute(SearchUseCase, _args("Books"))

    assert result.total_match_count == 0


async def test_a_search_cannot_ask_for_kinds_of_features_turned_off(
    world: World,
) -> None:
    """They are not in the workspace."""
    await world.set_workspace_feature(WorkspaceFeature.CHORES, False)

    with pytest.raises(UnavailableForContextError, match="Chore"):
        await world.execute(
            SearchUseCase, _args("Books", entity_tags=[NamedEntityTag.CHORE])
        )
