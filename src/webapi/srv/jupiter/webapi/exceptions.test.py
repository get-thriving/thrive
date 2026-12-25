"""Tests for how the WebAPI answers the errors its use cases raise.

Each handler is attached to a bare FastAPI app, as the app form attaches it, and
a route raises the error it handles. What a client gets is the status, a reason
for a person and a detail for the client: for the errors of a sign-in, a detail
that says no more than the reason, so it gives away nothing the error knew.
"""

import inspect
import logging
from dataclasses import dataclass
from typing import Any, cast

import jupiter.webapi.exceptions as exceptions_module
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from jupiter.core.testing.global_properties import make_global_properties
from jupiter.framework.appform.appform import handled_exception_type
from jupiter.webapi.config import JupiterExceptionHandler, JupiterWebApiProperties
from jupiter.webapi.exceptions import (
    AuthLinkErrorHandler,
    BigPlanMilestoneAlreadyExistsForDateHandler,
    ContactAlreadyExistsHandler,
    ContactInSignificantUseHandler,
    EmailAttemptVerificationExpiredHandler,
    EmailSendErrorHandler,
    EntityIsAlreadyActiveHandler,
    EntityIsAlreadyDraftHandler,
    InvalidAPIKeyErrorHandler,
    InvalidEmailAttemptVerificationStateHandler,
    InvalidLoginCredentialsHandler,
    InvalidLoginMethodHandler,
    InvalidOAuthGrantErrorHandler,
    InvalidOAuthRequestErrorHandler,
    JournalExistsForDatePeriodCombinationHandler,
    LicenseRequiredHandler,
    NoActiveEmailVerificationAttemptHandler,
    TagAlreadyExistsHandler,
    TimePlanExistsForDatePeriodCombinationHandler,
    TooManyEmailVerificationAttemptsHandler,
    UserAlreadyExistsButIsArchivedHandler,
    UserAlreadyExistsHandler,
    UserEmailAlreadyVerifiedHandler,
    UserNotAllowedAccessToEntityHandler,
    UserNotFoundHandler,
    WorkspaceAlreadyExistsHandler,
    WorkspaceNotFoundHandler,
)

# What the use case said, which some answers pass on and others keep back.
_SAID = "what the use case said"

_Handler = type[JupiterExceptionHandler[Any]]  # type: ignore[misc]


@dataclass(frozen=True)
class _Answer:
    """What a client gets for an error."""

    status: int
    reason: str
    # The message of the one validation item, or None for a plain detail.
    msg: str | None
    # The type of the validation item, or None for a plain detail.
    error_type: str | None = None


def _validation(status: int, reason: str, msg: str, error_type: str) -> _Answer:
    return _Answer(status, reason, msg, f"value_error.{error_type}")


_ANSWERS: dict[_Handler, _Answer] = {
    UserAlreadyExistsHandler: _validation(
        422,
        "A user with the same identity already seems to exist here!",
        _SAID,
        "useralreadyexistserror",
    ),
    UserAlreadyExistsButIsArchivedHandler: _validation(
        409,
        "This account was previously closed and cannot be used to sign in again.",
        _SAID,
        "useralreadyexistsbutisarchivederror",
    ),
    WorkspaceAlreadyExistsHandler: _validation(
        422,
        "A workspace already exists for this user!",
        _SAID,
        "workspacealreadyexistserror",
    ),
    InvalidLoginCredentialsHandler: _validation(
        422,
        "User email or password invalid",
        "User email or password invalid",
        "invalidlogincredentialserror",
    ),
    InvalidLoginMethodHandler: _validation(
        422, _SAID, _SAID, "invalidloginmethoderror"
    ),
    AuthLinkErrorHandler: _validation(422, _SAID, _SAID, "authlinkerror"),
    InvalidAPIKeyErrorHandler: _validation(
        422, "Invalid API key", _SAID, "invalidapikeyerror"
    ),
    UserEmailAlreadyVerifiedHandler: _validation(
        422,
        "The user's email is already verified",
        _SAID,
        "useremailalreadyverifiederror",
    ),
    UserNotFoundHandler: _validation(
        410, "User does not exist", "User does not exist", "usernotfounderror"
    ),
    WorkspaceNotFoundHandler: _validation(
        410,
        "Workspace does not exist",
        "Workspace does not exist",
        "workspacenotfounderror",
    ),
    TimePlanExistsForDatePeriodCombinationHandler: _validation(
        409,
        "Time plan already exists for this date and period combination",
        "Time plan already exists for this date and period combination",
        "timeplanexistsfordateperiodcombinationerror",
    ),
    BigPlanMilestoneAlreadyExistsForDateHandler: _validation(
        409,
        "Big plan milestone already exists for this date",
        "Big plan milestone already exists for this date",
        "bigplanmilestonealreadyexistsfordateerror",
    ),
    JournalExistsForDatePeriodCombinationHandler: _validation(
        409,
        "Journal already exists for this date and period combination",
        "Journal already exists for this date and period combination",
        "journalexistsfordateperiodcombinationerror",
    ),
    ContactAlreadyExistsHandler: _validation(
        409,
        "Contact already exists",
        "Contact already exists",
        "contactalreadyexistserror",
    ),
    ContactInSignificantUseHandler: _validation(
        422, "Contact is in significant use", _SAID, "contactinsignificantuseerror"
    ),
    TagAlreadyExistsHandler: _validation(
        409, "Tag already exists", "Tag already exists", "tagalreadyexistserror"
    ),
    EntityIsAlreadyActiveHandler: _validation(
        409, "Entity is already active", _SAID, "entityisalreadyactiveerror"
    ),
    EntityIsAlreadyDraftHandler: _validation(
        409, "Entity is already a draft", _SAID, "entityisalreadydrafterror"
    ),
    InvalidEmailAttemptVerificationStateHandler: _validation(
        422,
        "Email verification attempt is in an invalid state",
        _SAID,
        "invalidemailattemptverificationstateerror",
    ),
    EmailAttemptVerificationExpiredHandler: _validation(
        422,
        "Email verification attempt has expired",
        _SAID,
        "emailattemptverificationexpirederror",
    ),
    TooManyEmailVerificationAttemptsHandler: _validation(
        429,
        "Too many email verification attempts were created recently",
        _SAID,
        "toomanyemailverificationattemptserror",
    ),
    NoActiveEmailVerificationAttemptHandler: _validation(
        422,
        "No active email verification attempt exists",
        _SAID,
        "noactiveemailverificationattempt",
    ),
    UserNotAllowedAccessToEntityHandler: _Answer(
        401, "You are not allowed to access this entity", None
    ),
    LicenseRequiredHandler: _validation(
        402, "A license is needed to do this", _SAID, "licenserequirederror"
    ),
    EmailSendErrorHandler: _validation(
        502, "Failed to send verification email", _SAID, "emailsenderror"
    ),
    InvalidOAuthRequestErrorHandler: _Answer(400, "invalid_request", None),
    InvalidOAuthGrantErrorHandler: _Answer(400, "invalid_grant", None),
}


def _handlers_of_the_module() -> set[_Handler]:
    """The handlers the app form takes from the module: those defined in it."""
    return {
        obj
        for obj in vars(exceptions_module).values()
        if inspect.isclass(obj)
        and issubclass(obj, JupiterExceptionHandler)
        and obj.__module__ == exceptions_module.__name__
    }


def _client_raising(handler_type: _Handler) -> TestClient:
    """An app with the handler attached, whose one route raises its error."""
    exception_type = handled_exception_type(handler_type)
    app = FastAPI()
    handler_type(
        make_global_properties(),
        # No handler reads the WebAPI's own properties.
        cast(JupiterWebApiProperties, object()),
        exception_type,
    ).attach_handler(app)

    @app.get("/fails")
    async def fails() -> None:
        raise exception_type(_SAID)

    return TestClient(app, raise_server_exceptions=False)


def test_every_handler_of_the_module_has_its_answer_here() -> None:
    """A new handler is not left untested."""
    assert _handlers_of_the_module() == set(_ANSWERS)


@pytest.mark.parametrize(
    "handler_type",
    [
        pytest.param(h, id=h.__name__)
        for h in sorted(_ANSWERS, key=lambda h: h.__name__)
    ],
)
def test_an_error_gets_its_answer(handler_type: _Handler) -> None:
    """The status, the reason and the detail the client is given."""
    answer = _ANSWERS[handler_type]

    response = _client_raising(handler_type).get("/fails")

    assert response.status_code == answer.status
    body = response.json()
    assert body["reason"] == answer.reason
    if answer.msg is None:
        assert body["detail"] == _SAID
    else:
        assert body["detail"] == [
            {"loc": ["body"], "msg": answer.msg, "type": answer.error_type}
        ]


def test_a_failed_auth_link_is_logged_as_a_warning(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A link that went wrong is worth looking at, though the user is told why."""
    with caplog.at_level(logging.WARNING, logger=exceptions_module.__name__):
        _client_raising(AuthLinkErrorHandler).get("/fails")

    assert [
        r.getMessage() for r in caplog.records if r.name == exceptions_module.__name__
    ] == [f"Auth link error (AuthLinkError): {_SAID}"]
