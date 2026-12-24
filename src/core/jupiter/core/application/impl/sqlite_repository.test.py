"""Tests for the Sqlite based fast info repository."""

import pytest
from jupiter.core.application.impl.sqlite_repository import SqliteFastInfoRepository
from jupiter.core.application.testing import repository_checks
from jupiter.core.testing.world import World


async def test_is_what_sqlite_storage_uses(sqlite_world: World) -> None:
    """The Sqlite storage hands it out."""
    await repository_checks.repository_is(sqlite_world, SqliteFastInfoRepository)


async def test_summaries_are_of_what_the_user_can_see(sqlite_world: World) -> None:
    """Another user sees an entity once it is shared with them."""
    await repository_checks.summaries_are_of_what_the_user_can_see(sqlite_world)


async def test_archived_entities_come_only_when_asked_for(sqlite_world: World) -> None:
    """For every kind alike."""
    await repository_checks.archived_entities_come_only_when_asked_for(sqlite_world)


@pytest.mark.parametrize("allow_archived", [False, True])
async def test_every_kind_is_summarized(
    sqlite_world: World, allow_archived: bool
) -> None:
    """From its own collection."""
    await repository_checks.every_kind_is_summarized(sqlite_world, allow_archived)


@pytest.mark.parametrize("allow_archived", [False, True])
async def test_journals_are_found_in_a_date_range(
    sqlite_world: World, allow_archived: bool
) -> None:
    """Both ends included."""
    await repository_checks.journals_are_found_in_a_date_range(
        sqlite_world, allow_archived
    )


async def test_invites_are_for_the_one_invited(sqlite_world: World) -> None:
    """Until they acknowledge them."""
    await repository_checks.invites_are_for_the_one_invited(sqlite_world)


async def test_requests_are_for_the_owner_until_answered(sqlite_world: World) -> None:
    """Not for the one asking."""
    await repository_checks.requests_are_for_the_owner_until_answered(sqlite_world)
