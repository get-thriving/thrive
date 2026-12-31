"""Tests for the account that sends to Android devices."""

import json

import pytest
from jupiter.core.notifications.impl.firebase_account import FirebaseAccount
from jupiter.core.notifications.testing.keys import (
    A_FIREBASE_KEY,
    AN_APPLE_KEY,
    a_firebase_account,
    pem_of,
)


def test_it_is_read_from_the_file_google_gives() -> None:
    """With the project it sends for."""
    account = FirebaseAccount.from_json(json.dumps(a_firebase_account()))

    assert (account.project_id, account.email) == ("a-project", "push@a-project.test")
    assert account.private_key.private_numbers() == A_FIREBASE_KEY.private_numbers()
    assert "private_key" not in repr(account)


@pytest.mark.parametrize(
    "raw",
    [
        "junk",
        "[]",
        "{}",
        json.dumps(a_firebase_account(project_id=7)),
        json.dumps(a_firebase_account(private_key=7)),
        json.dumps(a_firebase_account(private_key="junk")),
        json.dumps(a_firebase_account(private_key=pem_of(AN_APPLE_KEY))),
    ],
    ids=[
        "junk",
        "a-list",
        "nothing",
        "project-is-no-text",
        "key-is-no-text",
        "key-is-junk",
        "another-kind-of-key",
    ],
)
def test_what_is_no_such_file_is_refused(raw: str) -> None:
    """Without saying what was in it."""
    with pytest.raises(ValueError, match="^Not the key of a Google service account$"):
        FirebaseAccount.from_json(raw)
