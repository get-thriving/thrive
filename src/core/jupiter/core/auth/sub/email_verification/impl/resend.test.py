"""Tests for the Resend email sender."""

import asyncio
import base64
from types import SimpleNamespace
from typing import Any

import httpx
import pytest
from jupiter.core.auth.sub.email_verification.impl.resend import (
    EmailSendError,
    ResendEmailSender,
)
from jupiter.core.auth.sub.email_verification.verification_code_plain import (
    VerificationCodePlain,
)
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.email_attachment import EmailAttachment


def _sender() -> ResendEmailSender:
    return ResendEmailSender(
        api_key="re_test_key", from_email=EmailAddress("hello@example.com")
    )


def _capture(
    monkeypatch: pytest.MonkeyPatch, status_code: int = 200
) -> list[dict[str, Any]]:
    posted: list[dict[str, Any]] = []

    async def post(self: httpx.AsyncClient, url: str, **kwargs: Any) -> Any:
        posted.append({"url": url, **kwargs})
        return SimpleNamespace(status_code=status_code, text="no")

    monkeypatch.setattr(httpx.AsyncClient, "post", post)
    return posted


def test_a_message_goes_out_with_its_files_attached(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    posted = _capture(monkeypatch)

    asyncio.run(
        _sender().send_message(
            EmailAddress("buyer@example.com"),
            "Your Thrive license",
            "<p>Here it is</p>",
            [EmailAttachment(file_name="thrive.thrive-license", text="a.b.c")],
        )
    )

    assert len(posted) == 1
    assert posted[0]["url"] == "https://api.resend.com/emails"
    assert posted[0]["headers"]["Authorization"] == "Bearer re_test_key"
    payload = posted[0]["json"]
    assert payload["from"] == "hello@example.com"
    assert payload["to"] == ["buyer@example.com"]
    assert payload["subject"] == "Your Thrive license"
    assert payload["html"] == "<p>Here it is</p>"
    assert payload["attachments"] == [
        {
            "filename": "thrive.thrive-license",
            "content": base64.b64encode(b"a.b.c").decode(),
        }
    ]


def test_a_message_with_no_files_has_no_attachments_key(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    posted = _capture(monkeypatch)

    asyncio.run(
        _sender().send_message(
            EmailAddress("buyer@example.com"), "Hello", "<p>Hi</p>", []
        )
    )

    assert "attachments" not in posted[0]["json"]


def test_a_message_resend_refuses_is_an_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _capture(monkeypatch, status_code=422)

    with pytest.raises(EmailSendError):
        asyncio.run(
            _sender().send_message(
                EmailAddress("buyer@example.com"), "Hello", "<p>Hi</p>", []
            )
        )


def test_a_verification_email_carries_the_code(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    posted = _capture(monkeypatch)

    asyncio.run(
        _sender().send_email(
            EmailAddress("new@example.com"), VerificationCodePlain("123-456")
        )
    )

    payload = posted[0]["json"]
    assert payload["to"] == ["new@example.com"]
    assert payload["subject"] == "Verify your Thrive email address"
    assert "<strong>123-456</strong>" in payload["html"]
