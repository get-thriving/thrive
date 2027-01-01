"""Tests for the Postgres repository of inbox tasks."""

from jupiter.core.common.sub.inbox_tasks.impl.postgres_repository import (
    PostgresInboxTaskRepository,
)
from jupiter.core.common.sub.inbox_tasks.testing import repository_checks
from jupiter.core.testing.world import World


async def test_is_what_postgres_storage_uses(postgres_world: World) -> None:
    """The Postgres storage hands it out."""
    await repository_checks.repository_is(postgres_world, PostgresInboxTaskRepository)


async def test_tasks_are_counted_and_found_by_owner(postgres_world: World) -> None:
    """Newest first, archived ones as asked, by status and by completion."""
    await repository_checks.tasks_are_counted_and_found_by_owner(postgres_world)


async def test_tasks_of_an_owner_come_in_pages(postgres_world: World) -> None:
    """With an offset and a limit, both or neither."""
    await repository_checks.tasks_of_an_owner_come_in_pages(postgres_world)


async def test_tasks_are_found_by_the_kind_of_their_owner(
    postgres_world: World,
) -> None:
    """In the collection, newest first, by id, status and completion."""
    await repository_checks.tasks_are_found_by_the_kind_of_their_owner(postgres_world)


async def test_tasks_are_found_by_when_they_were_last_modified(
    postgres_world: World,
) -> None:
    """From the start day, up to but not including the end day."""
    await repository_checks.tasks_are_found_by_when_they_were_last_modified(
        postgres_world
    )


async def test_completed_tasks_are_found_in_a_range_of_days(
    postgres_world: World,
) -> None:
    """Both days included, by the kind of their owner, without some ids."""
    await repository_checks.completed_tasks_are_found_in_a_range_of_days(postgres_world)


async def test_the_owners_with_tasks_left_to_do_are_found(
    postgres_world: World,
) -> None:
    """Archived and completed tasks do not count."""
    await repository_checks.the_owners_with_tasks_left_to_do_are_found(postgres_world)


async def test_how_tasks_turned_out_is_found(postgres_world: World) -> None:
    """By owner, in a range of due days, both included, archived ones too."""
    await repository_checks.how_tasks_turned_out_is_found(postgres_world)
