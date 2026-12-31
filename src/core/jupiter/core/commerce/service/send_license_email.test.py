"""Tests for emailing a self-hosted buyer the file of their license."""

from jupiter.core.commerce.service.send_license_email import SendLicenseEmailService
from jupiter.core.commerce.sub.issued_license.license_file import LicenseFile
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.url import URL
from jupiter.core.licensing.licensee_name import LicenseeName
from jupiter.core.licensing.testing.builders import (
    LICENSE_ENDS,
    dev_token,
    instance_claims,
)
from jupiter.core.testing.recording_email_sender import RecordingEmailSender

_BUYER = EmailAddress("buyer@example.com")
_PORTAL = URL("https://billing.stripe.test/login?a=1&b=2")


def _file(licensee_name: str | None) -> LicenseFile:
    return LicenseFile(
        file_name="thrive-2028-01-15.thrive-license",
        text=dev_token(instance_claims()),
        licensee_name=LicenseeName(licensee_name) if licensee_name else None,
        ends_at=LICENSE_ENDS,
    )


async def test_the_file_is_attached_and_the_email_says_what_to_do() -> None:
    """To the buyer, with the file, its end date and where to upload it."""
    sender = RecordingEmailSender()
    license_file = _file("The Smiths")

    await SendLicenseEmailService(sender, _PORTAL).do_it(_BUYER, license_file)

    (message,) = sender.messages
    assert message.email_address == _BUYER
    assert message.subject == "Your Thrive license"
    assert "Here is the license for The Smiths" in message.html_body
    assert str(LICENSE_ENDS.as_date()) in message.html_body
    assert "<strong>Admin</strong>" in message.html_body
    (attachment,) = message.attachments
    assert attachment.file_name == license_file.file_name
    assert attachment.text == str(license_file.text)


async def test_the_portal_link_is_given_escaped() -> None:
    """Where to manage the subscription, as HTML would have it."""
    sender = RecordingEmailSender()

    await SendLicenseEmailService(sender, _PORTAL).do_it(_BUYER, _file(None))

    body = sender.messages[0].html_body
    assert 'href="https://billing.stripe.test/login?a=1&amp;b=2"' in body
    assert "Here is the license for your Thrive instance" in body


async def test_with_no_portal_it_says_only_that_renewals_send_files() -> None:
    """No link to give, none given."""
    sender = RecordingEmailSender()

    await SendLicenseEmailService(sender, None).do_it(_BUYER, _file(None))

    body = sender.messages[0].html_body
    assert "href" not in body
    assert "Each renewal sends a new file" in body


async def test_the_name_the_buyer_typed_is_escaped() -> None:
    """A name with markup in it shows as text."""
    sender = RecordingEmailSender()

    await SendLicenseEmailService(sender, None).do_it(
        _BUYER, _file("<b>Smith & Co</b>")
    )

    body = sender.messages[0].html_body
    assert "&lt;b&gt;Smith &amp; Co&lt;/b&gt;" in body
    assert "<b>" not in body
