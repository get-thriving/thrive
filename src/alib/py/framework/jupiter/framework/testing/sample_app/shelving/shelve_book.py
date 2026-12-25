"""Shelve a book."""

from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.testing.sample.shelve_book import (
    ShelveBookArgs,
    ShelveBookResult,
)
from jupiter.framework.testing.sample_app_support import (
    SampleLoggedInMutationContext,
    SampleLoggedInMutationUseCase,
)


class ShelveBookUseCase(
    SampleLoggedInMutationUseCase[ShelveBookArgs, ShelveBookResult]
):
    """Put a book on a shelf."""

    async def _perform_mutation(
        self,
        progress_reporter: ProgressReporter,
        context: SampleLoggedInMutationContext,
        args: ShelveBookArgs,
    ) -> ShelveBookResult:
        self._ports.ledger.note(self.__class__.__name__, context.as_str(), args)
        return ShelveBookResult(ref_id=EntityId("1"), name=args.name, isbn=args.isbn)
