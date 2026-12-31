"""No-op email sender for environments without outbound email."""

from collections import deque
from typing import Final

from jupiter.core.auth.sub.email_verification.email_sender import EmailSender
from jupiter.core.auth.sub.email_verification.sent_message import SentMessage
from jupiter.core.auth.sub.email_verification.sent_message_attachment import (
    SentMessageAttachment,
)
from jupiter.core.auth.sub.email_verification.verification_code_plain import (
    VerificationCodePlain,
)
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.email_attachment import EmailAttachment
from jupiter.core.env import Env

_BOX_WIDTH = 52

# How many messages are kept to be read back, which is plenty for a test run and
# keeps an instance that runs for weeks from growing.
_KEPT_MESSAGES: Final[int] = 200


class NoOpEmailSender(EmailSender):
    """Email sender that prints verification codes in local development.

    Outside production it also keeps the messages it was asked to send, so that
    the tests can read what an instance would have emailed (`sent_to`).
    """

    def __init__(self, env: Env) -> None:
        """Constructor."""
        self._env = env
        self._sent: deque[SentMessage] = deque(maxlen=_KEPT_MESSAGES)

    def sent_to(self, email_address: EmailAddress) -> list[SentMessage]:
        """The messages kept for an address, oldest first."""
        return [
            message for message in self._sent if message.email_address == email_address
        ]

    async def send_email(
        self,
        email_address: EmailAddress,
        verification_code: VerificationCodePlain,
    ) -> None:
        """Print the verification email in local development."""
        if self._env != Env.LOCAL:
            return

        code = verification_code.code_raw
        recipient = str(email_address)
        top = "╔" + "═" * _BOX_WIDTH + "╗"
        bottom = "╚" + "═" * _BOX_WIDTH + "╝"
        divider = "╠" + "═" * _BOX_WIDTH + "╣"

        print()
        print(top)
        print(_box_line("Email Verification (local dev only)"))
        print(divider)
        print(_box_line(f"To:   {recipient}"))
        print(_box_line(""))
        print(_box_line("      ╭──────╮"))
        print(_box_line(f"      │ {code} │"))
        print(_box_line("      ╰──────╯"))
        print(divider)
        print(_box_line("No email was sent."))
        print(bottom)
        print(flush=True)

    async def send_message(
        self,
        email_address: EmailAddress,
        subject: str,
        html_body: str,
        attachments: list[EmailAttachment],
    ) -> None:
        """Keep the message for the tests, and print it in local development."""
        if self._env != Env.PRODUCTION:
            self._sent.append(
                SentMessage(
                    email_address=email_address,
                    subject=subject,
                    html_body=html_body,
                    attachments=[
                        SentMessageAttachment(
                            file_name=attachment.file_name, text=attachment.text
                        )
                        for attachment in attachments
                    ],
                )
            )
        if self._env != Env.LOCAL:
            return

        top = "╔" + "═" * _BOX_WIDTH + "╗"
        bottom = "╚" + "═" * _BOX_WIDTH + "╝"
        divider = "╠" + "═" * _BOX_WIDTH + "╣"

        print()
        print(top)
        print(_box_line("Email (local dev only)"))
        print(divider)
        print(_box_line(f"To:      {email_address}"))
        print(_box_line(f"Subject: {subject}"))
        for attachment in attachments:
            print(_box_line(f"Attached: {attachment.file_name}"))
        print(divider)
        print(_box_line("No email was sent."))
        print(bottom)
        print(flush=True)


def _box_line(content: str) -> str:
    """Format a line inside the dev email verification box."""
    inner_width = _BOX_WIDTH - 2
    if len(content) > inner_width:
        content = content[: inner_width - 3] + "..."
    return f"║ {content:<{inner_width}} ║"
