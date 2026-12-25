"""How the CLI answers a jammed shelf."""

import sys

from jupiter.framework.appform.cli.exception import CliExceptionHandler
from jupiter.framework.global_properties import GlobalProperties
from jupiter.framework.service_properties import ServiceProperties
from jupiter.framework.testing.sample_app.shelf_jammed_error import ShelfJammedError
from rich.console import Console


class ShelfJammedCliHandler(
    CliExceptionHandler[GlobalProperties, ServiceProperties, ShelfJammedError]
):
    """Say so, and stop with a code of its own."""

    def handle(self, console: Console, exception: ShelfJammedError) -> None:
        """Say so, and stop."""
        console.print(f"The shelf is jammed: {exception}")
        sys.exit(3)
