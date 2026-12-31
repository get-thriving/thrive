"""Tests for the password of a user."""

import pytest
from jupiter.core.auth.sub.local.password_new_plain import PasswordNewPlain
from jupiter.core.auth.sub.local.password_plain import PasswordPlain
from jupiter.core.auth.sub.local.root import (
    AuthLocal,
    IncorrectPasswordError,
    IncorrectRecoveryTokenError,
)
from jupiter.core.auth.sub.local.sub.recovery_token.plain import RecoveryTokenPlain
from jupiter.core.auth.sub.local.sub.recovery_token.root import RecoveryToken
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.testing.fixed_time_provider import DEFAULT_TEST_TIME

_CTX = make_domain_context(DEFAULT_TEST_TIME)
_OLD = "correct-horse"
_NEW = "battery-staple"


def _auth() -> AuthLocal:
    return AuthLocal.new_auth(
        _CTX,
        user_ref_id=EntityId("1"),
        password=PasswordNewPlain(_OLD),
        password_repeat=PasswordNewPlain(_OLD),
    ).assign_ref_id(EntityId("4"))


def test_a_new_auth_checks_the_password_it_was_made_with() -> None:
    """And no other."""
    auth = _auth()

    assert auth.user.ref_id == EntityId("1")
    assert auth.check_password_against(PasswordPlain(_OLD))
    assert not auth.check_password_against(PasswordPlain(_NEW))


def test_the_password_and_its_repeat_must_match() -> None:
    """A typo is caught before it locks the user out."""
    with pytest.raises(InputValidationError, match="match"):
        AuthLocal.new_auth(
            _CTX,
            user_ref_id=EntityId("1"),
            password=PasswordNewPlain(_OLD),
            password_repeat=PasswordNewPlain(_NEW),
        )


def test_changing_the_password_needs_the_current_one() -> None:
    """Then only the new one works."""
    auth = _auth()

    with pytest.raises(IncorrectPasswordError):
        auth.change_password(
            _CTX,
            current_password=PasswordPlain(_NEW),
            new_password=PasswordNewPlain(_NEW),
            new_password_repeat=PasswordNewPlain(_NEW),
        )
    with pytest.raises(InputValidationError, match="match"):
        auth.change_password(
            _CTX,
            current_password=PasswordPlain(_OLD),
            new_password=PasswordNewPlain(_NEW),
            new_password_repeat=PasswordNewPlain(_OLD),
        )
    changed = auth.change_password(
        _CTX,
        current_password=PasswordPlain(_OLD),
        new_password=PasswordNewPlain(_NEW),
        new_password_repeat=PasswordNewPlain(_NEW),
    )

    assert changed.check_password_against(PasswordPlain(_NEW))
    assert not changed.check_password_against(PasswordPlain(_OLD))


def test_resetting_the_password_needs_the_recovery_token_and_rotates_it() -> None:
    """The token is good once: a new one is handed back."""
    auth = _auth()
    token_entity, token = RecoveryToken.new_recovery_token(_CTX, auth.ref_id)

    with pytest.raises(IncorrectRecoveryTokenError):
        auth.reset_password(
            _CTX,
            recovery_token_entity=token_entity,
            recovery_token=RecoveryTokenPlain.new_recovery_token(),
            new_password=PasswordNewPlain(_NEW),
            new_password_repeat=PasswordNewPlain(_NEW),
        )
    with pytest.raises(InputValidationError, match="match"):
        auth.reset_password(
            _CTX,
            recovery_token_entity=token_entity,
            recovery_token=token,
            new_password=PasswordNewPlain(_NEW),
            new_password_repeat=PasswordNewPlain(_OLD),
        )
    reset, rotated, new_token = auth.reset_password(
        _CTX,
        recovery_token_entity=token_entity,
        recovery_token=token,
        new_password=PasswordNewPlain(_NEW),
        new_password_repeat=PasswordNewPlain(_NEW),
    )

    assert reset.check_password_against(PasswordPlain(_NEW))
    assert rotated.check_recovery_token(new_token)
    assert not rotated.check_recovery_token(token)
