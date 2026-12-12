"""Read back the emails an instance would have sent to an address."""

from jupiter.core.auth.sub.email_verification.impl.noop import NoOpEmailSender
from jupiter.core.auth.sub.email_verification.sent_message import SentMessage
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.config import (
    JupiterLoggedInReadonlyContext,
    JupiterLoggedInReadonlyUseCase,
)
from jupiter.core.env import Env
from jupiter.framework.errors import InputValidationError
from jupiter.framework.use_case import readonly_use_case
from jupiter.framework.use_case_io import (
    UseCaseArgsBase,
    UseCaseResultBase,
    use_case_args,
    use_case_result,
)


@use_case_args
class LoadSentEmailsArgs(UseCaseArgsBase):
    """Load sent emails args."""

    email_address: EmailAddress


@use_case_result
class LoadSentEmailsResult(UseCaseResultBase):
    """Load sent emails result."""

    # Oldest first.
    messages: list[SentMessage]


@readonly_use_case(exclude_globally=[Env.PRODUCTION])
class LoadSentEmailsUseCase(
    JupiterLoggedInReadonlyUseCase[LoadSentEmailsArgs, LoadSentEmailsResult]
):
    """Say what the instance emailed to an address, for the tests of what is sent.

    A test helper: it is not there in production. An instance with the no-op
    email sender keeps the last messages it was asked to send, and this reads them
    back, with their attachments, so that a test can see the email a purchase
    made. An instance that sends real email has nothing to read, and says so.
    """

    async def _execute(
        self,
        context: JupiterLoggedInReadonlyContext,
        args: LoadSentEmailsArgs,
    ) -> LoadSentEmailsResult:
        """Execute the command's action."""
        email_sender = self._ports.email_sender
        if not isinstance(email_sender, NoOpEmailSender):
            raise InputValidationError(
                "This instance sends real email, so there is none to read back. "
                "Run it with the no-op email sender."
            )
        return LoadSentEmailsResult(messages=email_sender.sent_to(args.email_address))
