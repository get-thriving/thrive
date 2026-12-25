"""A CLI command that is not a use case: say whether someone is signed in."""

from argparse import ArgumentParser, Namespace

from jupiter.framework.appform.cli.commands import Command
from rich.console import Console
from rich.text import Text


class ShowSessionCommand(Command):
    """Say whether someone is signed in, and leave a postscript."""

    def name(self) -> str:
        """The name of the command."""
        return "show-session"

    def description(self) -> str:
        """The description of the command."""
        return "Say whether someone is signed in"

    def build_parser(self, parser: ArgumentParser) -> None:
        """It takes no arguments."""

    async def run(self, console: Console, args: Namespace) -> None:
        """Say it."""
        session_info = self._session_storage.load_optional()
        console.print("signed in" if session_info is not None else "signed out")
        self.mark_postscript(Text("Come again"))
