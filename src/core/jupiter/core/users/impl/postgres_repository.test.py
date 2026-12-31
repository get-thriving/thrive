"""Tests for the Postgres based user repository."""

import pytest
from jupiter.core.testing.world import World
from jupiter.core.users.impl.postgres_repository import PostgresUserRepository
from jupiter.core.users.testing import repository_checks


async def test_is_what_postgres_storage_uses(postgres_world: World) -> None:
    """The Postgres storage hands it out."""
    await repository_checks.repository_is(postgres_world, PostgresUserRepository)


async def test_has_some_once_someone_signed_up(postgres_world: World) -> None:
    """The world's user counts."""
    await repository_checks.has_some_once_someone_signed_up(postgres_world)


async def test_loads_a_user_by_email_address(postgres_world: World) -> None:
    """The address a user signed up with finds them."""
    await repository_checks.loads_a_user_by_email_address(postgres_world)


async def test_raises_for_an_unknown_email_address(postgres_world: World) -> None:
    """No user, no guess."""
    await repository_checks.raises_for_an_unknown_email_address(postgres_world)


async def test_raises_its_own_error_for_an_unknown_id(postgres_world: World) -> None:
    """A missing user is a missing user."""
    await repository_checks.raises_its_own_error_for_an_unknown_id(postgres_world)


async def test_finds_light_users_by_ref_id(postgres_world: World) -> None:
    """Only the users asked for come back, unknown ids are skipped."""
    await repository_checks.finds_light_users_by_ref_id(postgres_world)


async def test_finds_no_light_users_for_no_ref_ids(postgres_world: World) -> None:
    """An empty ask is an empty answer."""
    await repository_checks.finds_no_light_users_for_no_ref_ids(postgres_world)


async def test_searches_by_name_or_email_prefix_in_name_order(
    postgres_world: World,
) -> None:
    """A prefix of the name or of the address matches, case aside."""
    await repository_checks.searches_by_name_or_email_prefix_in_name_order(
        postgres_world
    )


async def test_search_respects_the_limit_and_the_exclusions(
    postgres_world: World,
) -> None:
    """At most `limit` users, never an excluded one."""
    await repository_checks.search_respects_the_limit_and_the_exclusions(postgres_world)


async def test_search_leaves_archived_users_out(postgres_world: World) -> None:
    """An archived user is not found."""
    await repository_checks.search_leaves_archived_users_out(postgres_world)


@pytest.mark.parametrize("query", ["%", "_", "\\"])
async def test_search_treats_like_wildcards_as_text(
    postgres_world: World, query: str
) -> None:
    """`%`, `_` and a backslash in a query match only themselves."""
    await repository_checks.search_treats_like_wildcards_as_text(postgres_world, query)
