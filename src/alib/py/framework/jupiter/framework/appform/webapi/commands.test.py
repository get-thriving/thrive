"""Tests for the Web API's commands: what a use case is called and tagged over the web."""

import pytest
from jupiter.framework.appform.webapi.commands import UseCaseCommand
from jupiter.framework.testing.sample.rename_book import RenameBookArgs
from jupiter.framework.testing.sample.shelve_book import (
    ShelveBookArgs,
    ShelveBookResult,
)
from jupiter.framework.testing.sample_app import shelving
from jupiter.framework.testing.sample_app.greet_guest import GreetGuestUseCase
from jupiter.framework.testing.sample_app.guestbook.sign_guestbook import (
    SignGuestbookUseCase,
)
from jupiter.framework.testing.sample_app.shelving.rename_book import RenameBookUseCase
from jupiter.framework.testing.sample_app.shelving.shelve_book import ShelveBookUseCase
from jupiter.framework.testing.sample_web_api_app import sample_web_api_app


def _command(use_case_type: type) -> UseCaseCommand:  # type: ignore[type-arg]
    command = sample_web_api_app().app._use_case_commands[use_case_type]
    assert isinstance(command, UseCaseCommand)
    return command


def test_a_command_is_named_after_its_use_case() -> None:
    """The route, the name, and the operation id all come from the class name."""
    command = _command(ShelveBookUseCase)

    assert command._build_http_name() == "shelve-book"
    assert command._build_api_name() == "ShelveBook"
    assert command._build_operation_id() == "shelveBook"


def test_a_command_is_described_by_its_use_cases_docstring() -> None:
    """The docstring is what the API docs say about it."""
    assert _command(ShelveBookUseCase)._build_description() == "Put a book on a shelf."


def test_a_command_takes_and_gives_what_its_use_case_does() -> None:
    """The args and result are read from the use case's base."""
    shelve = _command(ShelveBookUseCase)
    rename = _command(RenameBookUseCase)

    assert (shelve._args_type, shelve._result_type) == (
        ShelveBookArgs,
        ShelveBookResult,
    )
    assert (rename._args_type, rename._result_type) == (RenameBookArgs, type(None))


def test_a_command_in_a_slice_is_tagged_by_the_slices_tag() -> None:
    """A package up the way that says its slice tag tags what is under it."""
    assert _command(ShelveBookUseCase)._build_tag == "book-shelving"


def test_a_slice_tag_can_be_worked_out_when_asked_for(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A slice tag that is a function is called."""
    monkeypatch.setattr(shelving, "SLICE_TAG", lambda: "shelf_work")

    assert _command(ShelveBookUseCase)._build_tag == "shelf-work"


def test_a_command_in_a_package_with_no_slice_tag_is_tagged_by_the_package() -> None:
    """The package the use case's module is in names its tag."""
    assert _command(SignGuestbookUseCase)._build_tag == "guestbook"


def test_a_command_at_the_top_of_the_root_is_tagged_by_its_module() -> None:
    """With no package to go by, the module names it."""
    assert _command(GreetGuestUseCase)._build_tag == "greet-guest"


def test_a_use_case_must_say_its_arguments_and_result() -> None:
    """In the type arguments of its base."""
    with pytest.raises(Exception, match="No args class found"):
        UseCaseCommand._infer_args_class(object())  # type: ignore[type-var]
    with pytest.raises(Exception, match="No result class found"):
        UseCaseCommand._infer_result_class(object())  # type: ignore[type-var]
