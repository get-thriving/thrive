"""Tests for syncing the external calendars, across workspaces."""

import pytest
from jupiter.core.apps.schedule.sub.external_sync_log.use_case.do_all import (
    ScheduleExternalSyncDoAllArgs,
    ScheduleExternalSyncDoAllUseCase,
)
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.testing.workspace_failures import FailsForOneWorkspace
from jupiter.core.testing.world import World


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
