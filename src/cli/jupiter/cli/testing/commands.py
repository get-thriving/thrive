"""Run the commands of the CLI against a `World`, as the command line would.

A command is built the way the CLI builds it, with the use case its type names,
and is given its arguments through its own parser. What it prints, and the
postscript the CLI prints after it, come back as plain text.
"""

import typing
from argparse import ArgumentParser
from pathlib import Path
from typing import TypeVar

from jupiter.cli.config import JupiterCliProperties
from jupiter.core.testing.world import World, realm_codec_registry
from jupiter.framework.appform.cli.commands import UseCaseCommand
from jupiter.framework.appform.cli.session_storage import SessionInfo, SessionStorage
from jupiter.framework.use_case import UseCase
from rich.console import Console

_CommandT = TypeVar("_CommandT", bound=UseCaseCommand)  # type: ignore[type-arg]

# Wide enough that no line the commands print is wrapped.
_WIDTH = 200


def cli_properties(session_path: Path) -> JupiterCliProperties:
    """The properties of a CLI that keeps its session at the given path."""
    return JupiterCliProperties(
        docs_url="https://docs.example.com",
        docs_init_workspace_url="https://docs.example.com/init",
        session_info_path=session_path,
        sqlite_db_url="sqlite+aiosqlite:///unused.sqlite",
        alembic_ini_path=Path("unused.ini"),
        alembic_migrations_path=Path("unused"),
        auth_token_secret="unused",  # nosec B106 - the commands sign nothing
    )


def logged_in(world: World, folder: Path) -> Path:
    """Store the session a `login` of the world's user would have, and say where."""
    session_path = folder / "session.json"
    SessionStorage(session_path, realm_codec_registry()).store(
        SessionInfo(auth_token_ext=world.auth_token_ext())
    )
    return session_path


def use_case_of(command_type: type[UseCaseCommand]) -> type[UseCase]:  # type: ignore[type-arg]
    """The use case a command runs, which is the first type it is given."""
    for base in getattr(command_type, "__orig_bases__", ()):
        args = typing.get_args(base)
        if args and isinstance(args[0], type) and issubclass(args[0], UseCase):
            return args[0]
    raise TypeError(f"{command_type.__name__} names no use case")


def a_command(
    world: World, command_type: type[_CommandT], session_path: Path
) -> _CommandT:
    """The command, built as the CLI builds it, on the world's use case."""
    return command_type(
        world.global_properties,
        cli_properties(session_path),
        realm_codec_registry(),
        SessionStorage(session_path, realm_codec_registry()),
        world.use_case(use_case_of(command_type)),
    )


async def run(command: UseCaseCommand, *argv: str) -> str:  # type: ignore[type-arg]
    """Run the command with the arguments, and say what it printed."""
    parser = ArgumentParser(prog=command.name())
    command.build_parser(parser)
    console = Console(record=True, width=_WIDTH, color_system=None)

    await command.run(console, parser.parse_args(list(argv)))

    shown = console.export_text()
    postscript = command.get_postscript()
    if postscript is not None:
        shown += postscript.plain
    return shown


async def run_command(
    world: World,
    folder: Path,
    command_type: type[UseCaseCommand],  # type: ignore[type-arg]
    *argv: str,
) -> str:
    """Log the world's user in, run the command with the arguments, say what it printed."""
    return await run(a_command(world, command_type, logged_in(world, folder)), *argv)
