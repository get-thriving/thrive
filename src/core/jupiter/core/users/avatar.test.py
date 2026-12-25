"""Tests for the avatar drawn from a user's name."""

import base64
import html
import re

import pytest
from jupiter.core.testing.codecs import read, stored
from jupiter.core.users.avatar import Avatar, AvatarDatabaseDecoder
from jupiter.core.users.name import UserName
from jupiter.framework.errors import InputValidationError

_PREFIX = "data:image/svg+xml;base64,"


def _initials_drawn(name: str) -> str:
    url = Avatar.from_user_name(UserName(name)).avatar_as_data_url
    assert url.startswith(_PREFIX)
    svg = base64.b64decode(url[len(_PREFIX) :]).decode("utf-8")
    found = re.search(r"<text [^>]*>([^<]*)</text>", svg)
    assert found is not None
    return html.unescape(found.group(1))


@pytest.mark.parametrize(
    ("name", "initials"),
    [
        ("maria", "M"),
        ("Ana Popescu", "AP"),
        ("Ana Maria Popescu", "AP"),
        ("ștefan  cel mare", "ȘM"),
        ("<b> & co", "<C"),
    ],
)
def test_it_shows_the_initials_of_the_first_and_last_words(
    name: str, initials: str
) -> None:
    assert _initials_drawn(name) == initials


def test_the_same_name_is_drawn_the_same_way() -> None:
    assert Avatar.from_user_name(UserName("Ana")) == Avatar.from_user_name(
        UserName("Ana")
    )


def test_what_is_drawn_can_be_read_back_from_the_database() -> None:
    avatar = Avatar.from_user_name(UserName("Ana Popescu"))

    assert AvatarDatabaseDecoder().from_raw_str(avatar.avatar_as_data_url) == avatar


def test_is_stored_as_its_data_url_and_only_an_svg_one_is_read() -> None:
    """Anything else is refused."""
    avatar = Avatar.from_user_name(UserName("Ada Lovelace"))

    assert read(Avatar, stored(avatar)) == avatar
    with pytest.raises(InputValidationError, match="doesn't look right"):
        read(Avatar, "data:image/png;base64,AAAA")
