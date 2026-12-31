"""Dust the shelves, a job the library runs every five minutes."""

from jupiter.framework.testing.sample_app_support import (
    SampleBackgroundMutationContext,
    SampleBackgroundMutationUseCase,
)
from jupiter.framework.use_case import background_mutation_use_case
from jupiter.framework.use_case_io import UseCaseArgsBase, use_case_args


@use_case_args
class DustShelvesArgs(UseCaseArgsBase):
    """Dust shelves args."""


@background_mutation_use_case("*/5 * * * *")
class DustShelvesUseCase(SampleBackgroundMutationUseCase[DustShelvesArgs, None]):
    """Dust every shelf."""

    async def _execute(
        self, context: SampleBackgroundMutationContext, args: DustShelvesArgs
    ) -> None:
        self._ports.ledger.note(self.__class__.__name__, context.as_str(), args)
