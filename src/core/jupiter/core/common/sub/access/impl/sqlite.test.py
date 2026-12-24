"""Tests for the Sqlite repositories of access control."""

from jupiter.core.common.sub.access.impl.sqlite import (
    SqliteAccessDomainRepository,
    SqliteAccessGrantRepository,
    SqliteAccessInviteRepository,
    SqliteAccessRequestRepository,
    SqliteAccessStatusRepository,
)
from jupiter.core.common.sub.access.testing import repository_checks
from jupiter.core.testing.world import World


async def test_are_what_sqlite_storage_uses(sqlite_world: World) -> None:
    """The Sqlite storage hands them out."""
    await repository_checks.repositories_are(
        sqlite_world,
        SqliteAccessDomainRepository,
        SqliteAccessGrantRepository,
        SqliteAccessRequestRepository,
        SqliteAccessInviteRepository,
        SqliteAccessStatusRepository,
    )


async def test_the_access_domain_is_loaded(sqlite_world: World) -> None:
    """There is always the one."""
    await repository_checks.the_access_domain_is_loaded(sqlite_world)


async def test_grants_are_found_by_entity_and_by_user(sqlite_world: World) -> None:
    """Archived ones only when asked for."""
    await repository_checks.grants_are_found_by_entity_and_by_user(sqlite_world)


async def test_shared_grants_leave_out_the_owners(sqlite_world: World) -> None:
    """With a user, or on what a user owns."""
    await repository_checks.shared_grants_leave_out_the_owners(sqlite_world)


async def test_a_grant_is_upserted_by_entity_and_user(sqlite_world: World) -> None:
    """Granting again changes the level of the grant there is."""
    await repository_checks.a_grant_is_upserted_by_entity_and_user(sqlite_world)


async def test_requests_are_found_by_entity_by_user_and_by_owner(
    sqlite_world: World,
) -> None:
    """Archived ones only when asked for."""
    await repository_checks.requests_are_found_by_entity_by_user_and_by_owner(
        sqlite_world
    )


async def test_a_request_is_upserted_by_entity_and_user(sqlite_world: World) -> None:
    """Asking again re-opens the request there is, at the new level."""
    await repository_checks.a_request_is_upserted_by_entity_and_user(sqlite_world)


async def test_invites_are_found_by_grant(sqlite_world: World) -> None:
    """Archived ones only when asked for."""
    await repository_checks.invites_are_found_by_grant(sqlite_world)


async def test_an_invite_is_upserted_by_grant(sqlite_world: World) -> None:
    """Inviting again brings back the archived invite there is."""
    await repository_checks.an_invite_is_upserted_by_grant(sqlite_world)


async def test_a_status_is_created_saved_loaded_and_removed(
    sqlite_world: World,
) -> None:
    """By its key, once."""
    await repository_checks.a_status_is_created_saved_loaded_and_removed(sqlite_world)


async def test_statuses_are_found_every_which_way(sqlite_world: World) -> None:
    """By domain, user and type, entity, grant, or entity and user."""
    await repository_checks.statuses_are_found_every_which_way(sqlite_world)


async def test_a_status_is_upserted_by_entity_and_user(sqlite_world: World) -> None:
    """Its level, reason and grant follow the last one."""
    await repository_checks.a_status_is_upserted_by_entity_and_user(sqlite_world)


async def test_an_archived_access_domain_is_not_loaded(sqlite_world: World) -> None:
    """It is the one there is."""
    await repository_checks.an_archived_access_domain_is_not_loaded(sqlite_world)
