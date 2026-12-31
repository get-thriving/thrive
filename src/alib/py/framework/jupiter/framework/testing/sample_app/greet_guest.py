"""Greet whoever comes in."""

from jupiter.framework.testing.sample_app_support import SampleGuestReadonlyUseCase
from jupiter.framework.use_case import GuestReadonlyContext
from jupiter.framework.use_case_io import (
    UseCaseArgsBase,
    UseCaseResultBase,
    use_case_args,
    use_case_result,
)


@use_case_args
class GreetGuestArgs(UseCaseArgsBase):
    """Greet guest args."""


@use_case_result
class GreetGuestResult(UseCaseResultBase):
    """Greet guest result."""

    greeting: str


class GreetGuestUseCase(SampleGuestReadonlyUseCase[GreetGuestArgs, GreetGuestResult]):
    """Say hello, to a reader by their id and to anyone else as a guest."""

    async def _execute(
        self, context: GuestReadonlyContext, args: GreetGuestArgs
    ) -> GreetGuestResult:
        whom = (
            "guest"
            if context.auth_token is None
            else f"reader {context.auth_token.user_ref_id}"
        )
        self._ports.ledger.note(self.__class__.__name__, whom, args)
        return GreetGuestResult(greeting=f"Hello, {whom}")
