"""Tests for the recovery token of a user's password."""

from jupiter.core.auth.sub.local.sub.recovery_token.plain import RecoveryTokenPlain
from jupiter.core.auth.sub.local.sub.recovery_token.root import RecoveryToken
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.testing.fixed_time_provider import DEFAULT_TEST_TIME

_CTX = make_domain_context(DEFAULT_TEST_TIME)


def test_a_new_token_is_handed_out_and_only_its_hash_kept() -> None:
    """The hash checks the token, and no other."""
    entity, token = RecoveryToken.new_recovery_token(_CTX, auth_ref_id=EntityId("4"))

    assert entity.auth.ref_id == EntityId("4")
    assert entity.check_recovery_token(token)
    assert not entity.check_recovery_token(RecoveryTokenPlain.new_recovery_token())
    assert token.token not in entity.recovery_token_hash.token_hash_raw


def test_rotating_gives_a_new_token_and_retires_the_old() -> None:
    """After a reset the token used is worth nothing."""
    entity, old = RecoveryToken.new_recovery_token(_CTX, auth_ref_id=EntityId("4"))

    rotated, new = entity.rotate(_CTX)

    assert new != old
    assert rotated.check_recovery_token(new)
    assert not rotated.check_recovery_token(old)
