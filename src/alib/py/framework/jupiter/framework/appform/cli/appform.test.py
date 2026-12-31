"""Tests for the CLI app form, on the sample app."""

import types
from pathlib import Path

import pytest
from jupiter.framework.appform.cli.session_storage import SessionInfo
from jupiter.framework.auth.auth_token_ext import AuthTokenExt
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.mutation_inovcation.invocation_record import (
    MutationInvocationResult,
)
from jupiter.framework.storage.repository import EntityNotFoundError
from jupiter.framework.testing.sample.book_name import BookName
from jupiter.framework.testing.sample.genre import Genre
from jupiter.framework.testing.sample.rename_book import RenameBookArgs
from jupiter.framework.testing.sample.shelve_book import ShelveBookArgs
from jupiter.framework.testing.sample_app.dust_shelves import DustShelvesUseCase
from jupiter.framework.testing.sample_app.greet_guest import GreetGuestUseCase
from jupiter.framework.testing.sample_app.guestbook.sign_guestbook import (
    SignGuestbookArgs,
    SignGuestbookUseCase,
)
from jupiter.framework.testing.sample_app.shelf_jammed_cli_handler import (
    ShelfJammedCliHandler,
)
from jupiter.framework.testing.sample_app.shelf_jammed_error import ShelfJammedError
from jupiter.framework.testing.sample_app.shelving.count_shelf import (
    CountShelfArgs,
    CountShelfResult,
    CountShelfUseCase,
)
from jupiter.framework.testing.sample_app.shelving.rename_book import RenameBookUseCase
from jupiter.framework.testing.sample_app.show_session import ShowSessionCommand
from jupiter.framework.testing.sample_app_support import (
    SampleCall,
    SampleLoggedInMutationContext,
    SampleLoggedInReadonlyContext,
)
from jupiter.framework.testing.sample_cli_app import (
    SampleCli,
    SampleCliGuestMutationCommand,
    SampleCliLoggedInMutationCommand,
    SampleCliLoggedInReadonlyCommand,
    sample_cli_app,
)
from jupiter.framework.testing.sample_properties import SampleGlobalProperties
from jupiter.framework.use_case import GuestMutationContext
from jupiter.framework.value import EnumValue
from rich.console import Console

_SHELVE_DUNE = [
    "shelve-book",
    "--name",
    "Dune",
    "--genre",
    "fiction",
    "--pages",
    "412",
    "--keywords",
    "sand",
]


class _ShelfNotFoundError(EntityNotFoundError):
    """A kind of not found the app has no handler of its own for."""


class _ClosedGlobalProperties(SampleGlobalProperties):
    """Global properties under which nothing is allowed."""

    def allows(
        self, only_for: list[EnumValue] | None, excluded: list[EnumValue] | None
    ) -> bool:
        """Nothing."""
        return False


@pytest.fixture()
def cli(tmp_path: Path) -> SampleCli:
    """The sample app's CLI, with nobody signed in."""
    return sample_cli_app(tmp_path)


@pytest.fixture()
def signed_in_cli(cli: SampleCli) -> SampleCli:
    """The sample app's CLI, with reader 7 signed in."""
    token = cli.stamper.stamp_for_general_long(EntityId("7"))
    cli.session_storage.store(SessionInfo(token.to_ext()))
    return cli


async def _run(cli: SampleCli, *argv: str) -> None:
    await cli.app.run(["sample", *argv])


def test_the_app_finds_every_kind_of_command(cli: SampleCli) -> None:
    """Use cases, an app's own command of a use case, and commands of no use case."""
    assert {c.name() for c in cli.app._use_case_commands.values()} == {
        "count-shelf",
        "greet-guest",
        "rename-book",
        "shelve-book",
        "sign-guestbook",
    }
    assert set(cli.app._commands) == {"show-session"}


async def test_version_says_the_apps_version(
    cli: SampleCli, capsys: pytest.CaptureFixture[str]
) -> None:
    """And runs nothing."""
    await _run(cli, "--version")

    assert capsys.readouterr().out == "1.2.3\n"
    assert cli.ledger.calls == []


async def test_no_command_shows_the_help(
    cli: SampleCli, capsys: pytest.CaptureFixture[str]
) -> None:
    """And runs nothing."""
    await _run(cli)

    assert "sign-guestbook" in capsys.readouterr().out
    assert cli.ledger.calls == []


async def test_an_unknown_command_is_an_error_of_the_command_line(
    cli: SampleCli,
) -> None:
    """Argparse says so and stops."""
    with pytest.raises(SystemExit) as stopped:
        await _run(cli, "borrow-book")

    assert stopped.value.code == 2


async def test_a_guest_command_runs_for_a_guest(cli: SampleCli) -> None:
    """Its args come from the flags."""
    await _run(cli, "sign-guestbook", "--message", "Lovely")

    assert cli.ledger.calls == [
        SampleCall("SignGuestbookUseCase", "guest", SignGuestbookArgs("Lovely"))
    ]


async def test_a_guest_command_knows_a_signed_in_reader(
    signed_in_cli: SampleCli,
) -> None:
    """Whoever is signed in is passed on."""
    await _run(signed_in_cli, "sign-guestbook", "--message", "Lovely")

    assert [c.context for c in signed_in_cli.ledger.calls] == ["reader"]


async def test_an_apps_own_command_renders_the_result(cli: SampleCli) -> None:
    """The app's command for a use case shows what it gave back."""
    await _run(cli, "greet-guest")

    assert cli.printed() == "Hello, guest\n"


async def test_a_command_of_no_use_case_runs_and_leaves_its_postscript(
    signed_in_cli: SampleCli,
) -> None:
    """The postscript is shown after the output, in a panel."""
    await _run(signed_in_cli, "show-session")

    printed = signed_in_cli.printed()
    assert printed.startswith("signed in\n")
    assert "PS." in printed
    assert "Come again" in printed


async def test_signed_in_commands_are_not_offered_to_nobody(cli: SampleCli) -> None:
    """With nobody signed in, they are not on the command line at all."""
    with pytest.raises(SystemExit) as stopped:
        await _run(cli, *_SHELVE_DUNE)

    assert stopped.value.code == 2
    assert cli.ledger.calls == []


async def test_a_signed_in_command_runs_for_the_reader_and_is_recorded(
    signed_in_cli: SampleCli,
) -> None:
    """The flags are decoded to the use case's args, and the run is recorded."""
    await _run(signed_in_cli, *_SHELVE_DUNE)

    assert signed_in_cli.ledger.calls == [
        SampleCall(
            "ShelveBookUseCase",
            "reader:7",
            ShelveBookArgs(
                name=BookName("Dune"),
                genre=Genre.FICTION,
                isbn=None,
                pages=412,
                keywords=["sand"],
            ),
        )
    ]
    [record] = signed_in_cli.recorder.records
    assert (record.name, record.context_str, record.result) == (
        "ShelveBookUseCase",
        "reader:7",
        MutationInvocationResult.SUCCESS,
    )


async def test_a_signed_in_command_takes_updates(signed_in_cli: SampleCli) -> None:
    """A flag left out leaves its field, a --clear- one clears it."""
    await _run(signed_in_cli, "rename-book", "--ref-id", "1", "--clear-isbn")

    [call] = signed_in_cli.ledger.calls
    assert isinstance(call.args, RenameBookArgs)
    assert call.args.ref_id == EntityId("1")
    assert not call.args.name.should_change
    assert call.args.isbn.should_change
    assert call.args.isbn.just_the_value is None


async def test_a_signed_in_read_takes_lists_and_flags(
    signed_in_cli: SampleCli,
) -> None:
    """A list is its flag repeated."""
    await _run(
        signed_in_cli,
        "count-shelf",
        "--genres",
        "history",
        "--genres",
        "science",
        "--include-lent",
    )

    assert [c.args for c in signed_in_cli.ledger.calls] == [
        CountShelfArgs(
            genre=None, genres=[Genre.HISTORY, Genre.SCIENCE], include_lent=True
        )
    ]


async def test_args_that_do_not_decode_say_what_is_wrong(
    signed_in_cli: SampleCli, capsys: pytest.CaptureFixture[str]
) -> None:
    """What could not be decoded is said, and nothing runs."""
    with pytest.raises(SystemExit) as stopped:
        await _run(signed_in_cli, *_SHELVE_DUNE, "--isbn", "nope")

    assert stopped.value.code == 1
    assert capsys.readouterr().out == (
        "Could not decode the body\nCould not decode value nope of type str\n"
    )
    assert signed_in_cli.ledger.calls == []


async def test_a_stored_token_that_is_not_valid_asks_to_sign_in_again(
    cli: SampleCli, capsys: pytest.CaptureFixture[str]
) -> None:
    """The use case refuses it, and the handler says what to do."""
    cli.session_storage.store(SessionInfo(AuthTokenExt("junk")))

    with pytest.raises(SystemExit) as stopped:
        await _run(cli, *_SHELVE_DUNE)

    assert stopped.value.code == 2
    assert "Please run 'init' or 'login'" in capsys.readouterr().out


async def test_an_error_the_app_has_a_handler_for_is_answered_by_it(
    signed_in_cli: SampleCli,
) -> None:
    """The app's handler says it on the console, and stops with its code."""
    signed_in_cli.ledger.fail_next_with(ShelfJammedError("shelf 3"))

    with pytest.raises(SystemExit) as stopped:
        await _run(signed_in_cli, *_SHELVE_DUNE)

    assert stopped.value.code == 3
    assert signed_in_cli.printed() == "The shelf is jammed: shelf 3\n"


async def test_an_error_is_answered_by_the_handler_of_what_it_is_a_kind_of(
    signed_in_cli: SampleCli, capsys: pytest.CaptureFixture[str]
) -> None:
    """A particular not found is answered as a not found."""
    signed_in_cli.ledger.fail_next_with(_ShelfNotFoundError("No shelf 9"))

    with pytest.raises(SystemExit) as stopped:
        await _run(signed_in_cli, *_SHELVE_DUNE)

    assert stopped.value.code == 1
    assert capsys.readouterr().out == "No shelf 9\n"


async def test_an_error_nothing_handles_comes_out(signed_in_cli: SampleCli) -> None:
    """It is not swallowed."""
    signed_in_cli.ledger.fail_next_with(KeyError("cloth"))

    with pytest.raises(KeyError, match="cloth"):
        await _run(signed_in_cli, *_SHELVE_DUNE)


async def test_signed_in_commands_the_global_properties_refuse_are_not_offered(
    tmp_path: Path,
) -> None:
    """Even to someone signed in."""
    cli = sample_cli_app(tmp_path, _ClosedGlobalProperties())
    token = cli.stamper.stamp_for_general_long(EntityId("7"))
    cli.session_storage.store(SessionInfo(token.to_ext()))

    with pytest.raises(SystemExit) as stopped:
        await _run(cli, *_SHELVE_DUNE)

    assert stopped.value.code == 2


async def test_guest_commands_the_global_properties_refuse_are_refused_on_running(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """They are offered, but the use case says it is not available."""
    cli = sample_cli_app(tmp_path, _ClosedGlobalProperties())

    with pytest.raises(SystemExit) as stopped:
        await _run(cli, "sign-guestbook", "--message", "Lovely")

    assert stopped.value.code == 1
    assert capsys.readouterr().out == "This action is not available\n"
    assert cli.ledger.calls == []


class _SignCommand(SampleCliGuestMutationCommand[SignGuestbookUseCase, None]):
    """Sign the guestbook, and say so."""

    def _render_result(
        self, console: Console, context: GuestMutationContext, result: None
    ) -> None:
        console.print("Signed")


class _RenameCommand(SampleCliLoggedInMutationCommand[RenameBookUseCase, None]):
    """Rename a book, and say so."""

    def _render_result(
        self, console: Console, context: SampleLoggedInMutationContext, result: None
    ) -> None:
        console.print(f"Renamed for {context.as_str()}")


class _CountCommand(
    SampleCliLoggedInReadonlyCommand[CountShelfUseCase, CountShelfResult]
):
    """Count a shelf, kept out of the help."""

    def _render_result(
        self,
        console: Console,
        context: SampleLoggedInReadonlyContext,
        result: CountShelfResult,
    ) -> None:
        console.print(f"{result.count} books")

    @property
    def should_appear_in_global_help(self) -> bool:
        return False


def _with_own_command(cli: SampleCli, command: type, use_case: type) -> None:  # type: ignore[type-arg]
    """Have the app run a use case with a command of its own, in place of the generic one."""
    del cli.app._use_case_commands[use_case]
    cli.app._add_use_case_command(command, use_case)


async def test_an_apps_own_commands_of_every_kind_render_their_results(
    signed_in_cli: SampleCli,
) -> None:
    _with_own_command(signed_in_cli, _SignCommand, SignGuestbookUseCase)
    _with_own_command(signed_in_cli, _RenameCommand, RenameBookUseCase)
    _with_own_command(signed_in_cli, _CountCommand, CountShelfUseCase)

    await _run(signed_in_cli, "sign-guestbook", "--message", "Lovely")
    await _run(signed_in_cli, "rename-book", "--ref-id", "1", "--clear-isbn")
    await _run(signed_in_cli, "count-shelf", "--genres", "fiction")

    assert signed_in_cli.printed() == "Signed\nRenamed for reader:7\n3 books\n"


async def test_a_command_kept_out_of_the_help_still_runs(
    signed_in_cli: SampleCli, capsys: pytest.CaptureFixture[str]
) -> None:
    _with_own_command(signed_in_cli, _CountCommand, CountShelfUseCase)

    with pytest.raises(SystemExit):
        await _run(signed_in_cli, "--help")
    await _run(signed_in_cli, "count-shelf", "--genres", "fiction")

    assert "count-shelf" not in capsys.readouterr().out.split("Sub-command help")[-1]
    assert signed_in_cli.printed() == "3 books\n"


def test_a_use_case_has_one_command(cli: SampleCli) -> None:
    """Of its own or generic, added once."""
    with pytest.raises(Exception, match="already added"):
        cli.app._add_use_case_command(_CountCommand, CountShelfUseCase)  # type: ignore[arg-type]
    with pytest.raises(Exception, match="already added"):
        cli.app._add_use_case_type(CountShelfUseCase)  # type: ignore[arg-type]


def test_a_command_of_no_use_case_is_added_once(cli: SampleCli) -> None:
    with pytest.raises(Exception, match="already added"):
        cli.app._add_command(ShowSessionCommand)


def test_an_error_has_one_handler(cli: SampleCli) -> None:
    with pytest.raises(Exception, match="already has an exception handler"):
        cli.app._add_exception_handler(ShelfJammedError, ShelfJammedCliHandler)


def test_a_command_of_a_job_is_refused(cli: SampleCli) -> None:
    """Jobs run on a schedule, not from the command line."""
    with pytest.raises(Exception, match="no use case a command runs"):
        cli.app._add_use_case_command(_CountCommand, DustShelvesUseCase)  # type: ignore[arg-type]


def test_the_config_root_must_say_how_to_run_each_kind_of_use_case(
    tmp_path: Path,
) -> None:
    with pytest.raises(
        Exception, match="Could not find GuestMutationCommand in _empty"
    ):
        sample_cli_app(tmp_path, config_root=types.ModuleType("_empty"))


async def test_a_guest_read_runs_without_a_command_of_its_own(
    cli: SampleCli,
) -> None:
    """The generic command runs it, and shows nothing of what it gave back."""
    del cli.app._use_case_commands[GreetGuestUseCase]  # type: ignore[arg-type]
    cli.app._add_use_case_type(GreetGuestUseCase)  # type: ignore[arg-type]

    await _run(cli, "greet-guest")

    assert cli.printed() == ""
    assert [call.context for call in cli.ledger.calls] == ["guest"]
