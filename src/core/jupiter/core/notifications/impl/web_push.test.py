"""Tests for sending a nudge to a browser."""

import logging
from collections.abc import Callable
from typing import Final

import httpx
import jwt
import pytest
from jupiter.core.notifications.impl.web_push import WebPush
from jupiter.core.notifications.impl.web_push_key import WebPushKey
from jupiter.core.notifications.push_answer import PushAnswer
from jupiter.core.notifications.testing.builders import a_notification, a_subscription
from jupiter.framework.testing.fixed_time_provider import FixedTimeProvider

_KEY: Final[WebPushKey] = WebPushKey.generate()


def _web_push(
    answer: Callable[[httpx.Request], httpx.Response], time: FixedTimeProvider
) -> WebPush:
    return WebPush(_KEY, "https://example.com", time, httpx.MockTransport(answer))


async def test_a_browser_is_posted_to(caplog: pytest.LogCaptureFixture) -> None:
    """Encrypted, signed, and good for as long as the nudge is."""
    asked: list[httpx.Request] = []

    def answer(request: httpx.Request) -> httpx.Response:
        asked.append(request)
        return httpx.Response(201)

    time = FixedTimeProvider()
    web_push = _web_push(answer, time)
    with caplog.at_level(logging.DEBUG):
        sent = await web_push.send(a_subscription(), a_notification())
    assert sent == PushAnswer.SENT
    # No library we call it with writes the address down either.
    assert "/fcm/send/one" not in caplog.text

    (request,) = asked
    assert request.method == "POST"
    assert str(request.url) == "https://fcm.googleapis.com/fcm/send/one"
    assert request.headers["ttl"] == "3600"
    assert request.headers["urgency"] == "high"
    assert request.headers["content-encoding"] == "aes128gcm"
    assert b"Read a book" not in request.content

    scheme, _, rest = request.headers["authorization"].partition(" ")
    token, key = (part.split("=", 1)[1] for part in rest.split(", "))
    assert (scheme, key) == ("vapid", web_push.public_key)
    claims = jwt.decode(
        token,
        _KEY.private_key.public_key(),
        algorithms=["ES256"],
        audience="https://fcm.googleapis.com",
        options={"verify_exp": False},
    )
    now = int(time.get_current_time().the_ts.timestamp())
    assert claims["sub"] == "https://example.com"
    assert now < claims["exp"] <= now + 24 * 3600


async def test_a_nudge_that_is_over_is_not_kept_for_later() -> None:
    """The push service may only hand it over right away."""
    ttls: list[str] = []

    def answer(request: httpx.Request) -> httpx.Response:
        ttls.append(request.headers["ttl"])
        return httpx.Response(201)

    time = FixedTimeProvider()
    time.advance(hours=2)
    await _web_push(answer, time).send(a_subscription(), a_notification())

    assert ttls == ["0"]


@pytest.mark.parametrize(
    ("status", "answer", "logged"),
    [
        (404, PushAnswer.DEVICE_GONE, None),
        (410, PushAnswer.DEVICE_GONE, None),
        (429, PushAnswer.TRY_AGAIN, logging.WARNING),
        (503, PushAnswer.TRY_AGAIN, logging.WARNING),
        (403, PushAnswer.TRY_AGAIN, logging.ERROR),
        # Following it would have us call who knows where.
        (302, PushAnswer.TRY_AGAIN, logging.ERROR),
    ],
)
async def test_what_the_push_service_answers_is_told(
    status: int,
    answer: PushAnswer,
    logged: int | None,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """And logged when it is trouble, without the address."""
    web_push = _web_push(
        lambda _: httpx.Response(status, headers={"location": "https://example.com"}),
        FixedTimeProvider(),
    )

    with caplog.at_level(logging.WARNING, logger="jupiter"):
        assert await web_push.send(a_subscription(), a_notification()) == answer

    levels = [r.levelno for r in caplog.records if r.name.startswith("jupiter")]
    assert levels == ([] if logged is None else [logged])
    assert "/fcm/send/one" not in caplog.text


async def test_a_push_service_that_is_not_there_is_tried_again(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """And the address is not in what is logged either."""

    def fail(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectTimeout(f"No answer from {request.url}")

    with caplog.at_level(logging.WARNING, logger="jupiter"):
        answer = await _web_push(fail, FixedTimeProvider()).send(
            a_subscription(), a_notification()
        )

    assert answer == PushAnswer.TRY_AGAIN
    assert "Could not reach fcm.googleapis.com: ConnectTimeout" in caplog.text
    assert "/fcm/send/one" not in caplog.text


async def test_an_address_of_a_service_we_stopped_knowing_is_gone() -> None:
    """Nothing is sent there."""

    def fail(request: httpx.Request) -> httpx.Response:
        raise AssertionError("Nothing should be sent")

    answer = await _web_push(fail, FixedTimeProvider()).send(
        a_subscription(host="push.example.com"), a_notification()
    )

    assert answer == PushAnswer.DEVICE_GONE
