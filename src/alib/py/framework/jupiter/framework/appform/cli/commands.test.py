"""Tests for the CLI's commands: the flags a use case's args become, and their defaults."""

import dataclasses
from argparse import ArgumentParser
from pathlib import Path

import pytest
from jupiter.framework.appform.cli import commands
from jupiter.framework.appform.cli.commands import Command, UseCaseCommand
from jupiter.framework.appform.cli.session_storage import SessionInfo
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.testing.sample.book_name import BookName
from jupiter.framework.testing.sample.dimensions import Dimensions
from jupiter.framework.testing.sample.genre import Genre
from jupiter.framework.testing.sample.isbn import Isbn
from jupiter.framework.testing.sample_app.greet_guest import GreetGuestUseCase
from jupiter.framework.testing.sample_app.guestbook.sign_guestbook import (
    SignGuestbookUseCase,
)
from jupiter.framework.testing.sample_app.shelving.count_shelf import CountShelfUseCase
from jupiter.framework.testing.sample_app.shelving.shelve_book import ShelveBookUseCase
from jupiter.framework.testing.sample_cli_app import SampleCli, sample_cli_app
from jupiter.framework.update_action import UpdateAction
from jupiter.framework.use_case_io import UseCaseArgsBase, use_case_args
from jupiter.framework.value import (
    AtomicValue,
    SecretValue,
    hashable_value,
    secret_value,
)
from pendulum.date import Date
from rich.text import Text


@hashable_value
class _Lent(AtomicValue[bool]):
    """Whether a book is lent out."""

    the_lent: bool


@hashable_value
class _Blob(AtomicValue[bytes]):  # type: ignore[type-var]
    """Some bytes, which the command line has no way to say."""

    the_blob: bytes


class _Shapeless:
    """A class that is no kind of value."""


@secret_value
class _Pin(SecretValue):
    """A secret number."""

    the_pin: str


@use_case_args
class _PlainArgs(UseCaseArgsBase):
    """Args of every plain kind."""

    name: BookName
    pages: int
    title: str
    due: Date
    pin: _Pin
    genre: Genre
    signed: bool
    lent: _Lent
    isbn: Isbn | None
    weight: float | None
    shelf_genre: Genre | None
    keywords: list[str]
    isbns: list[Isbn]
    genres: list[Genre]
    tags: list[str] | None
    finished: bool | None
    shown: bool = True


@use_case_args
class _UpdateArgs(UseCaseArgsBase):
    """Args of every kind of update."""

    name: UpdateAction[BookName]
    pages: UpdateAction[int]
    isbn: UpdateAction[Isbn | None]
    note: UpdateAction[str | None]
    signed: UpdateAction[bool]
    lent: UpdateAction[_Lent]
    genre: UpdateAction[Genre]
    shelf_genre: UpdateAction[Genre | None]
    keywords: UpdateAction[list[str]]
    tags: UpdateAction[list[str] | None]
    isbns: UpdateAction[list[Isbn]]


_REQUIRED = [
    "--name",
    "Dune",
    "--pages",
    "412",
    "--title",
    "D",
    "--due",
    "2026-06-15",
    "--pin",
    "1234",
    "--genre",
    "fiction",
    "--lent",
    "--keywords",
    "sand",
    "--isbns",
    "9780441013593",
    "--genres",
    "history",
]


def _parse(args_type: type[UseCaseArgsBase], argv: list[str]) -> dict[str, object]:
    parser = ArgumentParser()
    UseCaseCommand._build_parser_for_use_case_args(args_type, parser)
    return vars(parser.parse_args(argv))


def test_plain_args_become_flags_with_their_values() -> None:
    """Numbers are parsed, everything else is left as a string for the decoder."""
    parsed = _parse(_PlainArgs, _REQUIRED)

    assert parsed == {
        "name": "Dune",
        "pages": 412,
        "title": "D",
        "due": "2026-06-15",
        "pin": "1234",
        "genre": "fiction",
        "signed": False,
        "lent": True,
        "isbn": None,
        "weight": None,
        "shelf_genre": None,
        "keywords": ["sand"],
        "isbns": ["9780441013593"],
        "genres": ["history"],
        "tags": None,
        "finished": None,
        "shown": True,
    }


def test_a_bool_has_a_flag_for_each_way_and_its_default() -> None:
    """A bool is off unless its default says otherwise."""
    parsed = _parse(_PlainArgs, [*_REQUIRED, "--signed", "--no-shown"])

    assert (parsed["signed"], parsed["shown"]) == (True, False)


def test_an_optional_bool_left_out_is_not_asked_about() -> None:
    """None, so that a filter on it filters nothing, until a flag says which way."""
    assert _parse(_PlainArgs, _REQUIRED)["finished"] is None
    assert _parse(_PlainArgs, [*_REQUIRED, "--finished"])["finished"] is True
    assert _parse(_PlainArgs, [*_REQUIRED, "--no-finished"])["finished"] is False


def test_an_optional_value_can_be_given_or_cleared() -> None:
    """With its flag, or with --no- to say there is none."""
    parsed = _parse(_PlainArgs, [*_REQUIRED, "--weight", "1.5", "--no-isbn"])

    assert (parsed["weight"], parsed["isbn"]) == (1.5, None)


def test_a_list_is_its_flag_repeated() -> None:
    """Each time adds one more."""
    parsed = _parse(_PlainArgs, [*_REQUIRED, "--tags", "a", "--tags", "b"])

    assert parsed["tags"] == ["a", "b"]


@pytest.mark.parametrize("missing", ["--name", "--pages", "--genre", "--keywords"])
def test_a_required_arg_must_be_given(missing: str) -> None:
    """Leaving one out is an error of the command line."""
    at = _REQUIRED.index(missing)
    argv = _REQUIRED[:at] + _REQUIRED[at + 2 :]

    with pytest.raises(SystemExit):
        _parse(_PlainArgs, argv)


def test_an_enum_takes_only_its_values() -> None:
    """Anything else is refused by the parser."""
    at = _REQUIRED.index("--genre")
    argv = [*_REQUIRED[:at], "--genre", "poetry", *_REQUIRED[at + 2 :]]

    with pytest.raises(SystemExit):
        _parse(_PlainArgs, argv)


def test_updates_left_out_are_none_so_nothing_changes() -> None:
    """None is what the decoder turns into leaving a field as it is."""
    assert set(_parse(_UpdateArgs, []).values()) == {None}


def test_updates_given_carry_their_values() -> None:
    """Each kind of update, given."""
    parsed = _parse(
        _UpdateArgs,
        [
            "--name",
            "Emma",
            "--pages",
            "300",
            "--isbn",
            "9780441013593",
            "--note",
            "worn",
            "--no-signed",
            "--no-lent",
            "--genre",
            "science",
            "--shelf-genre",
            "history",
            "--keywords",
            "a",
            "--tags",
            "b",
            "--isbns",
            "9780441013593",
        ],
    )

    assert {k: v for k, v in parsed.items() if not k.startswith("clear_")} == {
        "name": "Emma",
        "pages": 300,
        "isbn": "9780441013593",
        "note": "worn",
        "signed": False,
        "lent": False,
        "genre": "science",
        "shelf_genre": "history",
        "keywords": ["a"],
        "tags": ["b"],
        "isbns": ["9780441013593"],
    }


def test_an_optional_update_can_be_cleared() -> None:
    """--clear- says to change it to nothing."""
    parsed = _parse(
        _UpdateArgs,
        ["--clear-isbn", "--clear-note", "--clear-shelf-genre", "--clear-tags"],
    )

    assert {k: v for k, v in parsed.items() if k.startswith("clear_")} == {
        "clear_isbn": True,
        "clear_note": True,
        "clear_shelf_genre": True,
        "clear_tags": True,
    }


def test_an_optional_update_cannot_be_both_given_and_cleared() -> None:
    """The two are exclusive."""
    with pytest.raises(SystemExit):
        _parse(_UpdateArgs, ["--isbn", "9780441013593", "--clear-isbn"])


def _args_with(**fields: type) -> type[UseCaseArgsBase]:
    odd: type[UseCaseArgsBase] = dataclasses.make_dataclass(
        "_OddArgs", list(fields.items()), bases=(UseCaseArgsBase,), frozen=True
    )
    return odd


@pytest.mark.parametrize(
    ("field_type", "match"),
    [
        (dict[str, int], "Unsupported field type"),
        (Dimensions, "Unsupported field type"),
        (int | str | None, "Not implemented - union"),
        (list[dict[str, int]], "Unsupported field type"),
        (UpdateAction[dict[str, int]], "Unsupported field type"),
        (UpdateAction[list[Dimensions]], "Unsupported field type"),
        (UpdateAction[Dimensions], "Unsupported field type"),
        (_Blob, "Unsupported field type"),
        (UpdateAction[_Blob], "Unsupported field type"),
        (UpdateAction[list[_Blob]], "Unsupported field type"),
        (UpdateAction[tuple[int, int]], "Unsupported field type"),
        (list[_Blob], "Unsupported field type"),
        (tuple[int, int], "Unsupported field type"),
        (_Shapeless, "Unsupported field type"),
    ],
)
def test_args_the_command_line_cannot_say_are_refused(
    field_type: type, match: str
) -> None:
    """Rather than a flag that cannot be filled in."""
    with pytest.raises(Exception, match=match):
        _parse(_args_with(odd=field_type), [])


@pytest.fixture()
def cli(tmp_path: Path) -> SampleCli:
    """The sample app's CLI."""
    return sample_cli_app(tmp_path)


def _command(cli: SampleCli, use_case_type: type) -> Command:
    return cli.app._use_case_commands[use_case_type]


def test_a_command_is_named_and_described_after_its_use_case(cli: SampleCli) -> None:
    """The class name, dashed, and the docstring."""
    command = _command(cli, ShelveBookUseCase)

    assert command.name() == "shelve-book"
    assert command.description() == "Put a book on a shelf."


def test_a_command_has_no_postscript_until_one_is_marked(cli: SampleCli) -> None:
    """What to say after the command's output."""
    command = _command(cli, ShelveBookUseCase)
    assert command.get_postscript() is None

    command.mark_postscript(Text("Done"))

    assert command.get_postscript() == Text("Done")


def test_only_mutations_report_progress_as_they_go(cli: SampleCli) -> None:
    """Reads have nothing to report but their result."""
    assert _command(cli, SignGuestbookUseCase).should_have_streaming_progress_report
    assert _command(cli, ShelveBookUseCase).should_have_streaming_progress_report
    assert not _command(cli, GreetGuestUseCase).should_have_streaming_progress_report
    assert not _command(cli, CountShelfUseCase).should_have_streaming_progress_report


def test_guest_commands_are_always_offered(cli: SampleCli) -> None:
    """They need nobody signed in."""
    command = _command(cli, SignGuestbookUseCase)

    assert command.is_allowed_globally
    assert command.is_allowed_for_component
    assert command.should_appear_in_global_help


def test_signed_in_commands_are_offered_only_to_someone_signed_in(
    cli: SampleCli,
) -> None:
    """With nobody signed in, they are not for this component."""
    shelve = _command(cli, ShelveBookUseCase)
    count = _command(cli, CountShelfUseCase)
    assert shelve.is_allowed_globally
    nobody = (shelve.is_allowed_for_component, count.is_allowed_for_component)

    cli.session_storage.store(
        SessionInfo(cli.stamper.stamp_for_general_long(EntityId("7")).to_ext())
    )

    reader = (shelve.is_allowed_for_component, count.is_allowed_for_component)
    assert (nobody, reader) == ((False, False), (True, True))


def test_test_helper_commands_are_hidden_and_quiet() -> None:
    """They are for tests, not for users to find in the help."""
    helper = commands.TestHelperCommand

    assert not helper.should_appear_in_global_help.fget(None)  # type: ignore[attr-defined]
    assert not helper.should_have_streaming_progress_report.fget(None)  # type: ignore[attr-defined]


def test_an_optional_value_can_name_none_first() -> None:
    """`None | int` is as optional as `int | None`."""
    assert _parse(_args_with(pages=None | int), [])["pages"] is None  # type: ignore[arg-type]


class _NotGeneric:
    """A use case that does not say its arguments."""


def test_a_use_case_must_say_its_arguments() -> None:
    """In the type arguments of its base."""
    with pytest.raises(Exception, match="No args class found"):
        UseCaseCommand._infer_args_class(_NotGeneric())  # type: ignore[type-var]
