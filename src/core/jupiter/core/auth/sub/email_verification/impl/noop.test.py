"""Tests for the no-op email sender."""

import asyncio

from jupiter.core.auth.sub.email_verification.impl.noop import NoOpEmailSender
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.email_attachment import EmailAttachment
from jupiter.core.env import Env

ADA = EmailAddress("ada@example.com")
GRACE = EmailAddress("grace@example.com")


def _send(sender: NoOpEmailSender, to: EmailAddress, subject: str = "Hi") -> None:
    asyncio.run(
        sender.send_message(
            to,
            subject,
            "<p>Hello</p>",
            [EmailAttachment(file_name="a.txt", text="the file")],
        )
    )


def test_what_was_sent_to_an_address_is_kept_with_its_files() -> None:
    sender = NoOpEmailSender(Env.LOCAL)

    _send(sender, ADA)

    [message] = sender.sent_to(ADA)
    assert message.subject == "Hi"
    assert message.html_body == "<p>Hello</p>"
    assert [(a.file_name, a.text) for a in message.attachments] == [
        ("a.txt", "the file")
    ]


def test_only_what_was_sent_to_the_address_asked_for_is_read_back() -> None:
    sender = NoOpEmailSender(Env.LOCAL)

    _send(sender, ADA, "First")
    _send(sender, GRACE, "Other")
    _send(sender, ADA, "Second")

    assert [message.subject for message in sender.sent_to(ADA)] == ["First", "Second"]
    assert sender.sent_to(EmailAddress("nobody@example.com")) == []


def test_nothing_is_kept_in_production() -> None:
    sender = NoOpEmailSender(Env.PRODUCTION)

    _send(sender, ADA)

    assert sender.sent_to(ADA) == []


def test_the_oldest_are_dropped_when_there_are_too_many() -> None:
    sender = NoOpEmailSender(Env.STAGING)

    for number in range(250):
        _send(sender, ADA, str(number))

    kept = [message.subject for message in sender.sent_to(ADA)]
    assert len(kept) == 200
    assert kept[0] == "50"
    assert kept[-1] == "249"
