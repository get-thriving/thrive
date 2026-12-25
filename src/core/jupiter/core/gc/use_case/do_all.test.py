"""Tests for collecting the garbage, across workspaces."""

import pytest
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.gc.use_case.do_all import GCDoAllArgs, GCDoAllUseCase
from jupiter.core.testing.workspace_failures import FailsForOneWorkspace
from jupiter.core.testing.world import World


async def test_a_workspace_that_fails_is_skipped_and_the_others_go_on(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Its error is logged, and the next workspace is still collected."""
    _, bobs = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")
    service = FailsForOneWorkspace(failing=world.workspace_ref_id)
    monkeypatch.setattr("jupiter.core.gc.use_case.do_all.GCService", service)

    await world.execute(GCDoAllUseCase, GCDoAllArgs())

    assert service.done == [bobs]
