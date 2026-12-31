"""Sign the guestbook."""

from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.testing.sample_app_support import SampleGuestMutationUseCase
from jupiter.framework.use_case import GuestMutationContext
from jupiter.framework.use_case_io import UseCaseArgsBase, use_case_args


@use_case_args
class SignGuestbookArgs(UseCaseArgsBase):
    """Sign guestbook args."""

    message: str


class SignGuestbookUseCase(SampleGuestMutationUseCase[SignGuestbookArgs, None]):
    """Leave a message in the guestbook."""

    async def _execute(
        self,
        progress_reporter: ProgressReporter,
        context: GuestMutationContext,
        args: SignGuestbookArgs,
    ) -> None:
        self._ports.ledger.note(
            self.__class__.__name__,
            "guest" if context.auth_token is None else "reader",
            args,
        )
