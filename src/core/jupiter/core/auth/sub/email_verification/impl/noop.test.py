"""Tests for the no-op email sender."""

import asyncio

import pytest
from jupiter.core.auth.sub.email_verification.impl.noop import NoOpEmailSender
from jupiter.core.auth.sub.email_verification.verification_code_plain import (
    VerificationCodePlain,
)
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


def test_a_local_instance_prints_the_code_instead_of_sending_it(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """In a box, with the address it was for."""
    asyncio.run(
        NoOpEmailSender(Env.LOCAL).send_email(ADA, VerificationCodePlain("123456"))
    )

    printed = capsys.readouterr().out
    assert "To:   ada@example.com" in printed
    assert "│ 123456 │" in printed
    assert "No email was sent." in printed


def test_a_local_instance_prints_a_message_instead_of_sending_it(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """With its subject, cut to fit the box, and its files."""
    _send(NoOpEmailSender(Env.LOCAL), ADA, "A subject far too long " * 4)

    lines = capsys.readouterr().out.splitlines()
    assert any(line.startswith("║ Subject: A subject far") for line in lines)
    assert any(line.endswith("... ║") for line in lines)
    assert "║ Attached: a.txt" in "\n".join(lines)
    assert len({len(line) for line in lines if line}) == 1


def test_only_a_local_instance_prints(capsys: pytest.CaptureFixture[str]) -> None:
    """Elsewhere nothing is printed, as there is no one to read it."""
    sender = NoOpEmailSender(Env.STAGING)

    asyncio.run(sender.send_email(ADA, VerificationCodePlain("123456")))
    _send(sender, ADA)

    assert capsys.readouterr().out == ""
