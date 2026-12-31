"""The CLI command of greeting a guest, which shows the greeting it gets back."""

from jupiter.framework.testing.sample_app.greet_guest import (
    GreetGuestResult,
    GreetGuestUseCase,
)
from jupiter.framework.testing.sample_cli_app import SampleCliGuestReadonlyCommand
from jupiter.framework.use_case import GuestReadonlyContext
from rich.console import Console


class GreetGuestCommand(
    SampleCliGuestReadonlyCommand[GreetGuestUseCase, GreetGuestResult]
):
    """Greet a guest, and show the greeting."""

    def _render_result(
        self,
        console: Console,
        context: GuestReadonlyContext,
        result: GreetGuestResult,
    ) -> None:
        console.print(result.greeting)
