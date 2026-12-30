"""Tests for encrypting a web push."""

import base64

import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from jupiter.core.notifications.impl.web_push_encryption import (
    MAX_WEB_PUSH_BYTES,
    encrypt_web_push,
)
from jupiter.core.notifications.testing.builders import a_subscription
from jupiter.core.notifications.web_push_subscription import WebPushSubscription


def _bytes(raw: str) -> bytes:
    return base64.urlsafe_b64decode(raw + "=" * (-len(raw) % 4))


def test_the_example_of_the_standard_comes_out() -> None:
    """RFC 8291, section 5: https://www.rfc-editor.org/rfc/rfc8291#section-5."""
    encrypted = encrypt_web_push(
        b"When I grow up, I want to be a watermelon",
        WebPushSubscription(
            endpoint="https://push.example.net/push/JzLQ3raZJfFBR0aqvOMsLrt54w4rJUsV",
            public_key=_bytes(
                "BCVxsr7N_eNgVRqvHtD0zTZsEc6-VV-JvLexhqUzORcx"
                "aOzi6-AYWXvTBHm4bjyPjs7Vd8pZGH6SRpkNtoIAiw4"
            ),
            auth_secret=_bytes("BTBZMqHH6r4Tts7J_aSIgg"),
        ),
        salt=_bytes("DGv6ra1nlYgDCS1FRnbzlw"),
        sender_key=ec.derive_private_key(
            int.from_bytes(
                _bytes("yfWPiYE-n46HLnH0KqZOF1fJJU3MYrct3AELtAQ-oRw"), "big"
            ),
            ec.SECP256R1(),
        ),
    )

    assert encrypted == _bytes(
        "DGv6ra1nlYgDCS1FRnbzlwAAEABBBP4z9KsN6nGRTbVYI_c7VJSPQTBtkgcy27ml"
        "mlMoZIIgDll6e3vCYLocInmYWAmS6TlzAC8wEqKK6PBru3jl7A_yl95bQpu6cVPT"
        "pK4Mqgkf1CXztLVBSt2Ks3oZwbuwXPXLWyouBWLVWGNWQexSgSxsj_Qulcy4a-fN"
    )


def test_no_two_pushes_look_the_same() -> None:
    """Even of the same thing to the same browser, and no push service minds the size."""
    browser = WebPushSubscription.from_json(a_subscription())
    content = b"a" * MAX_WEB_PUSH_BYTES

    one, two = encrypt_web_push(content, browser), encrypt_web_push(content, browser)

    assert one != two
    assert len(one) == 4096


def test_what_is_too_long_is_refused() -> None:
    """The push service would refuse it."""
    with pytest.raises(Exception, match="can't be longer"):
        encrypt_web_push(
            b"a" * (MAX_WEB_PUSH_BYTES + 1),
            WebPushSubscription.from_json(a_subscription()),
        )
