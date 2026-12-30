"""Tests for sending a nudge to an Android device."""

import json
import logging
from collections.abc import Callable
from typing import Final
from urllib.parse import parse_qs

import httpx
import jwt
import pytest
from jupiter.core.notifications.impl.firebase_account import FirebaseAccount
from jupiter.core.notifications.impl.firebase_push import FirebasePush
from jupiter.core.notifications.push_answer import PushAnswer
from jupiter.core.notifications.testing.builders import a_notification
from jupiter.core.notifications.testing.keys import A_FIREBASE_KEY, a_firebase_account
from jupiter.framework.testing.fixed_time_provider import FixedTimeProvider

_TOKEN: Final[str] = "a-phone:" + "x" * 40
_ACCOUNT: Final[FirebaseAccount] = FirebaseAccount.from_json(
    json.dumps(a_firebase_account())
)


class _Google:
    """Lets anyone in, and answers a push with what it is told to."""

    def __init__(self, answer: Callable[[httpx.Request], httpx.Response]) -> None:
        self._answer = answer
        self.let_in: list[httpx.Request] = []
        self.pushes: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        if request.url.host == "oauth2.googleapis.com":
            self.let_in.append(request)
            return httpx.Response(
                200,
                json={"access_token": f"pass-{len(self.let_in)}", "expires_in": 3600},
            )
        self.pushes.append(request)
        return self._answer(request)


def _firebase_push(
    google: Callable[[httpx.Request], httpx.Response], time: FixedTimeProvider
) -> FirebasePush:
    return FirebasePush(_ACCOUNT, time, transport=httpx.MockTransport(google))


async def test_an_android_phone_is_posted_to() -> None:
    """What it shows and opens, and good for as long as the nudge is."""
    google = _Google(lambda _: httpx.Response(200, json={"name": "one"}))

    answer = await _firebase_push(google, FixedTimeProvider()).send(
        _TOKEN, a_notification()
    )

    assert answer == PushAnswer.SENT
    (push,) = google.pushes
    assert (
        str(push.url)
        == "https://fcm.googleapis.com/v1/projects/a-project/messages:send"
    )
    assert push.headers["authorization"] == "Bearer pass-1"
    assert json.loads(push.content) == {
        "message": {
            "token": _TOKEN,
            "notification": {"title": "1 habit left today", "body": "Read a book"},
            "data": {"path": "/app/workspace/core/inbox-tasks"},
            "android": {
                "ttl": "3600s",
                "priority": "HIGH",
                "notification": {"channel_id": "nudges"},
            },
        }
    }


async def test_google_lets_us_in_with_what_we_sign() -> None:
    """For pushes alone, and for an hour at a time."""
    google = _Google(lambda _: httpx.Response(200))
    time = FixedTimeProvider()
    firebase_push = _firebase_push(google, time)

    for minutes in (0, 58, 1):
        time.advance(minutes=minutes)
        await firebase_push.send(_TOKEN, a_notification())

    assert [it.headers["authorization"] for it in google.pushes] == [
        "Bearer pass-1",
        "Bearer pass-1",
        "Bearer pass-2",
    ]
    form = parse_qs(google.let_in[0].content.decode())
    assert form["grant_type"] == ["urn:ietf:params:oauth:grant-type:jwt-bearer"]
    claims = jwt.decode(
        form["assertion"][0],
        A_FIREBASE_KEY.public_key(),
        algorithms=["RS256"],
        audience="https://oauth2.googleapis.com/token",
        options={"verify_exp": False, "verify_iat": False},
    )
    assert claims["iss"] == "push@a-project.test"
    assert claims["scope"] == "https://www.googleapis.com/auth/firebase.messaging"
    assert claims["exp"] - claims["iat"] == 3600


async def test_a_nudge_that_is_over_is_not_kept_for_later() -> None:
    """It says so with no time left, and not with less than none."""
    google = _Google(lambda _: httpx.Response(200))
    time = FixedTimeProvider()
    time.advance(minutes=61)

    await _firebase_push(google, time).send(_TOKEN, a_notification())

    assert json.loads(google.pushes[0].content)["message"]["android"]["ttl"] == "0s"


def _refusal(status: int, *details: dict[str, object]) -> httpx.Response:
    return httpx.Response(status, json={"error": {"details": details}})


@pytest.mark.parametrize(
    ("response", "answer", "logged"),
    [
        (_refusal(404, {"errorCode": "UNREGISTERED"}), PushAnswer.DEVICE_GONE, None),
        (
            _refusal(
                400,
                {"errorCode": "INVALID_ARGUMENT"},
                {"fieldViolations": [{"field": "message.token"}]},
            ),
            PushAnswer.DEVICE_GONE,
            None,
        ),
        (
            _refusal(403, {"errorCode": "SENDER_ID_MISMATCH"}),
            PushAnswer.TRY_AGAIN,
            logging.ERROR,
        ),
        # Of a project that isn't there, and so nothing to do with the device.
        (_refusal(404), PushAnswer.TRY_AGAIN, logging.ERROR),
        (_refusal(429), PushAnswer.TRY_AGAIN, logging.WARNING),
        (httpx.Response(503, text="Busy"), PushAnswer.TRY_AGAIN, logging.WARNING),
    ],
)
async def test_what_firebase_answers_is_told(
    caplog: pytest.LogCaptureFixture,
    response: httpx.Response,
    answer: PushAnswer,
    logged: int | None,
) -> None:
    """And logged, without the token, when something is off."""
    firebase_push = _firebase_push(_Google(lambda _: response), FixedTimeProvider())

    with caplog.at_level(logging.DEBUG):
        assert await firebase_push.send(_TOKEN, a_notification()) == answer

    levels = [r.levelno for r in caplog.records if r.name.startswith("jupiter")]
    assert levels == ([] if logged is None else [logged])
    assert _TOKEN not in caplog.text


async def test_when_google_does_not_let_us_in_nothing_is_sent(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """It is about our account, and so ours to fix."""
    firebase_push = _firebase_push(lambda _: httpx.Response(401), FixedTimeProvider())

    answer = await firebase_push.send(_TOKEN, a_notification())

    assert answer == PushAnswer.TRY_AGAIN
    assert "Google did not let us in, with 401" in caplog.text


async def test_when_google_is_not_there_it_is_tried_again(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Neither to let us in nor for the push."""

    def fail(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectTimeout(f"No answer from {request.url}")

    answer = await _firebase_push(fail, FixedTimeProvider()).send(
        _TOKEN, a_notification()
    )

    assert answer == PushAnswer.TRY_AGAIN
    assert "Could not reach Firebase: ConnectTimeout" in caplog.text
