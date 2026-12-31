"""Tests for a test reading back what an instance emailed."""

import dataclasses

import pytest
from jupiter.core.auth.sub.email_verification.impl.noop import NoOpEmailSender
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.email_attachment import EmailAttachment
from jupiter.core.env import Env
from jupiter.core.test_helper.use_case.load_sent_emails import (
    LoadSentEmailsArgs,
    LoadSentEmailsUseCase,
)
from jupiter.core.testing.world import World
from jupiter.framework.errors import InputValidationError

_BOB = EmailAddress("bob@example.com")


async def test_what_was_sent_to_an_address_comes_back(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Oldest first, with its attachments, and only for that address."""
    sender = NoOpEmailSender(Env.LOCAL)
    monkeypatch.setattr(
        world, "ports", dataclasses.replace(world.ports, email_sender=sender)
    )
    await sender.send_message(_BOB, "First", "<p>1</p>", [])
    await sender.send_message(
        EmailAddress("carol@example.com"), "Not Bob's", "<p>x</p>", []
    )
    await sender.send_message(
        _BOB,
        "Second",
        "<p>2</p>",
        [EmailAttachment(file_name="license.thrive-license", text="token")],
    )

    result = await world.execute(
        LoadSentEmailsUseCase, LoadSentEmailsArgs(email_address=_BOB)
    )

    assert [m.subject for m in result.messages] == ["First", "Second"]
    [attachment] = result.messages[1].attachments
    assert attachment.file_name == "license.thrive-license"


async def test_an_instance_that_sends_real_email_has_none_to_read(
    world: World,
) -> None:
    """It says so."""
    with pytest.raises(InputValidationError, match="real email"):
        await world.execute(
            LoadSentEmailsUseCase, LoadSentEmailsArgs(email_address=_BOB)
        )


def test_is_not_in_production() -> None:
    """It is for tests."""
    assert LoadSentEmailsUseCase.get_excluded_globally() == [Env.PRODUCTION]
