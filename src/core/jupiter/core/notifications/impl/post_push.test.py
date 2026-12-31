"""Tests for posting a push."""

import logging

import httpx
import pytest
from jupiter.core.notifications.impl.post_push import post_push


async def test_it_is_posted_without_a_trace(caplog: pytest.LogCaptureFixture) -> None:
    """No library we call it with writes down where to."""
    asked: list[httpx.Request] = []

    def answer(request: httpx.Request) -> httpx.Response:
        asked.append(request)
        return httpx.Response(400, json={"reason": "BadDeviceToken"})

    with caplog.at_level(logging.DEBUG):
        response = await post_push(
            httpx.MockTransport(answer),
            "https://push.test/a-secret",
            headers={"apns-topic": "io.test"},
            content=b"{}",
        )

    (request,) = asked
    assert (request.method, str(request.url)) == ("POST", "https://push.test/a-secret")
    assert (request.headers["apns-topic"], request.content) == ("io.test", b"{}")
    assert response.json() == {"reason": "BadDeviceToken"}
    assert "a-secret" not in caplog.text
