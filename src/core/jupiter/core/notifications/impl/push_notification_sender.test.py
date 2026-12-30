"""Tests for the sender of nudges."""

import base64
import json
import logging
from collections.abc import Callable
from typing import Final

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from jupiter.core.notifications.impl.push_notification_sender import (
    PushNotificationSender,
)
from jupiter.core.notifications.impl.web_push_key import WebPushKey
from jupiter.core.notifications.push_address import PushAddress
from jupiter.core.notifications.push_answer import PushAnswer
from jupiter.core.notifications.push_channel import PushChannel
from jupiter.core.notifications.testing.builders import (
    A_BROWSERS_KEY,
    A_BROWSERS_SECRET,
    a_notification,
    a_subscription,
    an_address,
)
from jupiter.framework.testing.fixed_time_provider import FixedTimeProvider

_KEY: Final[WebPushKey] = WebPushKey.generate()


def _sender(
    answer: Callable[[httpx.Request], httpx.Response], time: FixedTimeProvider
) -> PushNotificationSender:
    return PushNotificationSender(
        _KEY, "https://example.com", time, httpx.MockTransport(answer)
    )


def _bytes(raw: str) -> bytes:
    return base64.urlsafe_b64decode(raw + "=" * (-len(raw) % 4))


def _read(
    pushed: bytes,
    key: ec.EllipticCurvePrivateKey = A_BROWSERS_KEY,
    auth_secret: bytes = A_BROWSERS_SECRET,
) -> bytes:
    """Read a push the way a browser does, which is the other half of RFC 8291."""
    salt, sender_public_key, encrypted = pushed[:16], pushed[21:86], pushed[86:]
    public_key = key.public_key().public_bytes(
        serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint
    )

    def derive(secret: bytes, salt: bytes, info: bytes, length: int) -> bytes:
        return HKDF(hashes.SHA256(), length, salt, info).derive(secret)

    key_material = derive(
        key.exchange(
            ec.ECDH(),
            ec.EllipticCurvePublicKey.from_encoded_point(
                ec.SECP256R1(), sender_public_key
            ),
        ),
        auth_secret,
        b"WebPush: info\x00" + public_key + sender_public_key,
        32,
    )
    content = AESGCM(
        derive(key_material, salt, b"Content-Encoding: aes128gcm\x00", 16)
    ).decrypt(
        derive(key_material, salt, b"Content-Encoding: nonce\x00", 12), encrypted, None
    )
    assert content[-1:] == b"\x02"
    return content[:-1]


def test_the_example_of_the_standard_is_read() -> None:
    """So these tests read as a browser does: RFC 8291, section 5."""
    read = _read(
        _bytes(
            "DGv6ra1nlYgDCS1FRnbzlwAAEABBBP4z9KsN6nGRTbVYI_c7VJSPQTBtkgcy27ml"
            "mlMoZIIgDll6e3vCYLocInmYWAmS6TlzAC8wEqKK6PBru3jl7A_yl95bQpu6cVPT"
            "pK4Mqgkf1CXztLVBSt2Ks3oZwbuwXPXLWyouBWLVWGNWQexSgSxsj_Qulcy4a-fN"
        ),
        ec.derive_private_key(
            int.from_bytes(
                _bytes("q1dXpw3UpT5VOmu_cf_v6ih07Aems3njxI-JWgLcM94"), "big"
            ),
            ec.SECP256R1(),
        ),
        _bytes("BTBZMqHH6r4Tts7J_aSIgg"),
    )

    assert read == b"When I grow up, I want to be a watermelon"


async def test_a_browser_is_posted_to(caplog: pytest.LogCaptureFixture) -> None:
    """Encrypted, signed, and good for as long as the nudge is."""
    asked: list[httpx.Request] = []

    def answer(request: httpx.Request) -> httpx.Response:
        asked.append(request)
        return httpx.Response(201)

    time = FixedTimeProvider()
    sender = _sender(answer, time)
    with caplog.at_level(logging.DEBUG):
        sent = await sender.send(an_address(), a_notification())
    assert sent == PushAnswer.SENT
    # No library we call it with writes the address down either.
    assert "/fcm/send/one" not in caplog.text

    (request,) = asked
    assert request.method == "POST"
    assert str(request.url) == "https://fcm.googleapis.com/fcm/send/one"
    assert request.headers["ttl"] == "3600"
    assert request.headers["urgency"] == "high"
    assert request.headers["content-encoding"] == "aes128gcm"
    assert request.content[16:21] == (4096).to_bytes(4, "big") + b"\x41"
    assert json.loads(_read(request.content)) == {
        "title": "1 habit left today",
        "text": "Read a book",
        "path": "/app/workspace/core/inbox-tasks",
    }

    scheme, _, rest = request.headers["authorization"].partition(" ")
    token, key = (part.split("=", 1)[1] for part in rest.split(", "))
    assert (scheme, key) == ("vapid", sender.web_push_public_key)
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


async def test_no_two_pushes_look_the_same() -> None:
    """Even of the same thing to the same browser, and as long as one can be."""
    asked: list[bytes] = []

    def answer(request: httpx.Request) -> httpx.Response:
        asked.append(request.content)
        return httpx.Response(201)

    sender = _sender(answer, FixedTimeProvider())
    await sender.send(an_address(), a_notification(text=""))
    room = 3993 - len(_read(asked.pop()))
    longest = a_notification(text="a" * room)
    await sender.send(an_address(), longest)
    await sender.send(an_address(), longest)

    one, two = asked
    assert one != two
    assert _read(one) == _read(two)
    # No push service minds this size, and any may mind a longer one.
    assert len(one) == 4096
    with pytest.raises(Exception, match="can't be longer"):
        await sender.send(an_address(), a_notification(text="a" * (room + 1)))
    assert len(asked) == 2


async def test_a_nudge_that_is_over_is_not_kept_for_later() -> None:
    """The push service may only hand it over right away."""
    ttls: list[str] = []

    def answer(request: httpx.Request) -> httpx.Response:
        ttls.append(request.headers["ttl"])
        return httpx.Response(201)

    time = FixedTimeProvider()
    time.advance(hours=2)
    await _sender(answer, time).send(an_address(), a_notification())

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
    sender = _sender(
        lambda _: httpx.Response(status, headers={"location": "https://example.com"}),
        FixedTimeProvider(),
    )

    with caplog.at_level(logging.WARNING, logger="jupiter"):
        assert await sender.send(an_address(), a_notification()) == answer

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
        answer = await _sender(fail, FixedTimeProvider()).send(
            an_address(), a_notification()
        )

    assert answer == PushAnswer.TRY_AGAIN
    assert "Could not reach fcm.googleapis.com: ConnectTimeout" in caplog.text
    assert "/fcm/send/one" not in caplog.text


async def test_an_address_of_a_service_we_stopped_knowing_is_gone() -> None:
    """Nothing is sent there."""

    def fail(request: httpx.Request) -> httpx.Response:
        raise AssertionError("Nothing should be sent")

    answer = await _sender(fail, FixedTimeProvider()).send(
        PushAddress(PushChannel.WEB_PUSH, a_subscription(host="push.example.com")),
        a_notification(),
    )

    assert answer == PushAnswer.DEVICE_GONE
