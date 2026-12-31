"""Tests for the Sqlite based user repository."""

import pytest
from jupiter.core.testing.world import World
from jupiter.core.users.impl.sqlite_repository import SqliteUserRepository
from jupiter.core.users.root import UserRepository
from jupiter.core.users.testing import repository_checks


async def test_is_what_sqlite_storage_uses(sqlite_world: World) -> None:
    """The Sqlite storage hands it out."""
    await repository_checks.repository_is(sqlite_world, SqliteUserRepository)


async def test_has_some_once_someone_signed_up(sqlite_world: World) -> None:
    """The world's user counts."""
    await repository_checks.has_some_once_someone_signed_up(sqlite_world)


async def test_loads_a_user_by_email_address(sqlite_world: World) -> None:
    """The address a user signed up with finds them."""
    await repository_checks.loads_a_user_by_email_address(sqlite_world)


async def test_raises_for_an_unknown_email_address(sqlite_world: World) -> None:
    """No user, no guess."""
    await repository_checks.raises_for_an_unknown_email_address(sqlite_world)


async def test_raises_its_own_error_for_an_unknown_id(sqlite_world: World) -> None:
    """A missing user is a missing user."""
    await repository_checks.raises_its_own_error_for_an_unknown_id(sqlite_world)


async def test_finds_light_users_by_ref_id(sqlite_world: World) -> None:
    """Only the users asked for come back, unknown ids are skipped."""
    await repository_checks.finds_light_users_by_ref_id(sqlite_world)


async def test_finds_no_light_users_for_no_ref_ids(sqlite_world: World) -> None:
    """An empty ask is an empty answer."""
    await repository_checks.finds_no_light_users_for_no_ref_ids(sqlite_world)


async def test_searches_by_name_or_email_prefix_in_name_order(
    sqlite_world: World,
) -> None:
    """A prefix of the name or of the address matches, case aside."""
    await repository_checks.searches_by_name_or_email_prefix_in_name_order(sqlite_world)


async def test_search_respects_the_limit_and_the_exclusions(
    sqlite_world: World,
) -> None:
    """At most `limit` users, never an excluded one."""
    await repository_checks.search_respects_the_limit_and_the_exclusions(sqlite_world)


async def test_search_leaves_archived_users_out(sqlite_world: World) -> None:
    """An archived user is not found."""
    await repository_checks.search_leaves_archived_users_out(sqlite_world)


@pytest.mark.parametrize("query", ["%", "_", "\\"])
async def test_search_treats_like_wildcards_as_text(
    sqlite_world: World, query: str
) -> None:
    """`%`, `_` and a backslash in a query match only themselves."""
    await repository_checks.search_treats_like_wildcards_as_text(sqlite_world, query)


async def test_has_none_in_an_empty_world(bare_world: World) -> None:
    """A new instance has no users."""
    async with bare_world.uow() as uow:
        assert not await uow.get(UserRepository).has_any()
