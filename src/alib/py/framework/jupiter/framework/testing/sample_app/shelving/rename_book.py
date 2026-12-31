"""Rename a book."""

from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.testing.sample.rename_book import RenameBookArgs
from jupiter.framework.testing.sample_app_support import (
    SampleLoggedInMutationContext,
    SampleLoggedInMutationUseCase,
)


class RenameBookUseCase(SampleLoggedInMutationUseCase[RenameBookArgs, None]):
    """Give a book another name."""

    async def _perform_mutation(
        self,
        progress_reporter: ProgressReporter,
        context: SampleLoggedInMutationContext,
        args: RenameBookArgs,
    ) -> None:
        self._ports.ledger.note(self.__class__.__name__, context.as_str(), args)
