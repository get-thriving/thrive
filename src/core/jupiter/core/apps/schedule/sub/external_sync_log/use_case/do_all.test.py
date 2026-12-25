"""Tests for syncing the external calendars, across workspaces."""

from types import SimpleNamespace

import pytest
from jupiter.core.apps.schedule.sub.external_sync_log.use_case.do_all import (
    ScheduleExternalSyncDoAllArgs,
    ScheduleExternalSyncDoAllUseCase,
)
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.testing.workspace_failures import FailsForOneWorkspace
from jupiter.core.testing.world import World
from jupiter.core.users.root import User
from jupiter.framework.base.entity_id import EntityId


async def test_a_workspace_that_fails_is_skipped_and_the_others_go_on(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Its error is logged, and the next workspace is still synced."""
    _, bobs = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")
    service = FailsForOneWorkspace(failing=world.workspace_ref_id)
    monkeypatch.setattr(
        "jupiter.core.apps.schedule.sub.external_sync_log.use_case.do_all.ScheduleExternalSyncService",
        service,
    )

    await world.execute(
        ScheduleExternalSyncDoAllUseCase, ScheduleExternalSyncDoAllArgs()
    )

    assert service.done == [bobs]


async def test_a_read_only_workspace_is_left_alone(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Its license has run out: nothing is synced into it."""
    bob, bobs = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")
    service = FailsForOneWorkspace(failing=EntityId("0"))
    monkeypatch.setattr(
        "jupiter.core.apps.schedule.sub.external_sync_log.use_case.do_all.ScheduleExternalSyncService",
        service,
    )

    class ReadOnlyForBob:
        def __init__(self, *_args: object) -> None:
            pass

        async def do_it(self, _uow: object, user: User, _when: object) -> object:
            return SimpleNamespace(is_read_only=user.ref_id == bob)

    monkeypatch.setattr(
        "jupiter.core.apps.schedule.sub.external_sync_log.use_case.do_all.ResolveAccessService",
        ReadOnlyForBob,
    )

    await world.execute(
        ScheduleExternalSyncDoAllUseCase, ScheduleExternalSyncDoAllArgs()
    )

    assert service.done == [world.workspace_ref_id]
    assert bobs not in service.done
