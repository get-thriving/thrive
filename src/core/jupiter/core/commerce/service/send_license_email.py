"""Email a self-hosted buyer the file of their license."""

import html

from jupiter.core.auth.sub.email_verification.email_sender import EmailSender
from jupiter.core.commerce.sub.issued_license.license_file import LicenseFile
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.email_attachment import EmailAttachment
from jupiter.core.common.url import URL


class SendLicenseEmailService:
    """Send the file of a license to the address its buyer gave Stripe.

    The email is what a buyer has to go on after paying, so it says what to do
    with the file, and where to manage the subscription: Stripe's own login page
    for the portal, which asks only for the email address, since the buyer has no
    account here. The name on the license comes from what the buyer typed, so it
    is escaped, as the body is HTML.
    """

    def __init__(self, email_sender: EmailSender, portal_login_url: URL | None) -> None:
        """Constructor."""
        self._email_sender = email_sender
        self._portal_login_url = portal_login_url

    async def do_it(self, email: EmailAddress, license_file: LicenseFile) -> None:
        """Send the file, which is attached."""
        licensee = (
            "your Thrive instance"
            if license_file.licensee_name is None
            else html.escape(str(license_file.licensee_name))
        )
        paragraphs = [
            f"<p>Here is the license for {licensee}. It covers the period up to "
            f"{license_file.ends_at.as_date()}, and then a few weeks more while "
            "the next payment is taken.</p>",
            "<p>To use it, sign in to your Thrive instance as an administrator, "
            "open <strong>Admin</strong>, then <strong>License</strong>, and "
            "choose the attached file. Nothing else needs to change, and your "
            "data stays where it is.</p>",
        ]
        if self._portal_login_url is not None:
            paragraphs.append(
                "<p>To change the card, see your invoices or cancel, "
                f'<a href="{html.escape(str(self._portal_login_url))}">log in to '
                "the billing portal</a> with this email address. Each renewal "
                "sends a new file, which you upload the same way.</p>"
            )
        else:
            paragraphs.append(
                "<p>Each renewal sends a new file, which you upload the same way.</p>"
            )
        await self._email_sender.send_message(
            email,
            "Your Thrive license",
            "".join(paragraphs),
            [
                EmailAttachment(
                    file_name=license_file.file_name,
                    text=str(license_file.text),
                )
            ],
        )
