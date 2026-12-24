"""Tests for the Postgres based fast info repository."""

import pytest
from jupiter.core.application.impl.postgres_repository import (
    PostgresFastInfoRepository,
    _db_json_list,
)
from jupiter.core.application.testing import repository_checks
from jupiter.core.testing.world import World


async def test_is_what_postgres_storage_uses(postgres_world: World) -> None:
    """The Postgres storage hands it out."""
    await repository_checks.repository_is(postgres_world, PostgresFastInfoRepository)


async def test_summaries_are_of_what_the_user_can_see(postgres_world: World) -> None:
    """Another user sees an entity once it is shared with them."""
    await repository_checks.summaries_are_of_what_the_user_can_see(postgres_world)


async def test_archived_entities_come_only_when_asked_for(
    postgres_world: World,
) -> None:
    """For every kind alike."""
    await repository_checks.archived_entities_come_only_when_asked_for(postgres_world)


@pytest.mark.parametrize("allow_archived", [False, True])
async def test_every_kind_is_summarized(
    postgres_world: World, allow_archived: bool
) -> None:
    """From its own collection."""
    await repository_checks.every_kind_is_summarized(postgres_world, allow_archived)


@pytest.mark.parametrize("allow_archived", [False, True])
async def test_journals_are_found_in_a_date_range(
    postgres_world: World, allow_archived: bool
) -> None:
    """Both ends included."""
    await repository_checks.journals_are_found_in_a_date_range(
        postgres_world, allow_archived
    )


async def test_invites_are_for_the_one_invited(postgres_world: World) -> None:
    """Until they acknowledge them."""
    await repository_checks.invites_are_for_the_one_invited(postgres_world)


async def test_requests_are_for_the_owner_until_answered(postgres_world: World) -> None:
    """Not for the one asking."""
    await repository_checks.requests_are_for_the_owner_until_answered(postgres_world)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (["a", 1], ["a", 1]),
        ('["a", 1]', ["a", 1]),
        (b'["a"]', ["a"]),
        (None, []),
    ],
)
def test_a_json_list_column_reads_as_any_driver_gives_it(
    value: object, expected: list[object]
) -> None:
    """A list from JSONB, text from a plain column, or nothing."""
    assert _db_json_list(value) == expected


def test_a_json_list_column_of_anything_else_is_refused() -> None:
    """Such as a number."""
    with pytest.raises(TypeError, match="got int"):
        _db_json_list(3)
