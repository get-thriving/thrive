"""Tests for the Postgres based journal and journal stats repositories."""

from jupiter.core.apps.journals.impl.postgres_repository import (
    PostgresJournalRepository,
    PostgresJournalStatsRepository,
)
from jupiter.core.apps.journals.testing import repository_checks
from jupiter.core.testing.world import World


async def test_are_what_postgres_storage_uses(postgres_world: World) -> None:
    """The Postgres storage hands them out."""
    await repository_checks.repositories_are(
        postgres_world, PostgresJournalRepository, PostgresJournalStatsRepository
    )


async def test_journals_are_found_by_period_and_day(postgres_world: World) -> None:
    """Those of the periods asked for, written from the first day to the last."""
    await repository_checks.journals_are_found_by_period_and_day(postgres_world)


async def test_archived_journals_are_found_as_asked(postgres_world: World) -> None:
    """All of them, those archived for some reasons, or none."""
    await repository_checks.archived_journals_are_found_as_asked(postgres_world)


async def test_a_journal_is_written_once_per_period(postgres_world: World) -> None:
    """Two weekly journals in one week clash, a daily one besides does not."""
    await repository_checks.a_journal_is_written_once_per_period(postgres_world)


async def test_stats_are_made_once_per_journal(postgres_world: World) -> None:
    """With the journal, so a second set is refused."""
    await repository_checks.stats_are_made_once_per_journal(postgres_world)


async def test_stats_are_saved_found_and_removed(postgres_world: World) -> None:
    """For one journal or several."""
    await repository_checks.stats_are_saved_found_and_removed(postgres_world)


async def test_stats_of_an_unknown_journal_are_not_found(postgres_world: World) -> None:
    """Nothing is kept for it, and nothing can be changed."""
    await repository_checks.stats_of_an_unknown_journal_are_not_found(postgres_world)
