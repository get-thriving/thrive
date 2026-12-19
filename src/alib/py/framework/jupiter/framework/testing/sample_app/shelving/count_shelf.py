"""Count the books on a shelf."""

from jupiter.framework.testing.sample.genre import Genre
from jupiter.framework.testing.sample_app_support import (
    SampleLoggedInReadonlyContext,
    SampleLoggedInReadonlyUseCase,
)
from jupiter.framework.use_case_io import (
    UseCaseArgsBase,
    UseCaseResultBase,
    use_case_args,
    use_case_result,
)


@use_case_args
class CountShelfArgs(UseCaseArgsBase):
    """Count shelf args."""

    genre: Genre | None
    genres: list[Genre]
    include_lent: bool


@use_case_result
class CountShelfResult(UseCaseResultBase):
    """Count shelf result."""

    count: int


class CountShelfUseCase(
    SampleLoggedInReadonlyUseCase[CountShelfArgs, CountShelfResult]
):
    """Count the books on a shelf."""

    async def _execute(
        self, context: SampleLoggedInReadonlyContext, args: CountShelfArgs
    ) -> CountShelfResult:
        self._ports.ledger.note(self.__class__.__name__, context.as_str(), args)
        return CountShelfResult(count=3)
