"""Tests for an MCP key."""

from jupiter.core.machine_access.key_secret_plain import KeySecretPlain
from jupiter.core.machine_access.sub.mcp_key.mcp_key_summary import MCPKeySummary
from jupiter.core.machine_access.sub.mcp_key.name import MCPKeyName
from jupiter.core.machine_access.sub.mcp_key.root import MCPKey
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.testing.fixed_time_provider import DEFAULT_TEST_TIME
from jupiter.framework.update_action import UpdateAction

_CTX = make_domain_context(DEFAULT_TEST_TIME)


def _key(secret: KeySecretPlain) -> MCPKey:
    return MCPKey.new_mcp_key(
        _CTX,
        machine_access_domain_ref_id=EntityId("2"),
        name=MCPKeyName("Laptop"),
        secret_plain=secret,
    ).assign_ref_id(EntityId("5"))


def test_a_key_keeps_only_the_hash_of_its_secret() -> None:
    """With its size and last four characters, to show the user which it is."""
    secret = KeySecretPlain.generate()

    key = _key(secret)

    assert key.machine_access_domain.ref_id == EntityId("2")
    assert key.key_hash.check_against(secret)
    assert not key.key_hash.check_against(KeySecretPlain.generate())
    assert key.key_size == len(secret.secret_raw)
    assert key.last_four_digits == secret.secret_raw[-4:]


def test_updating_a_key_renames_it_or_leaves_it() -> None:
    """Only the name can change, never the secret."""
    key = _key(KeySecretPlain.generate())

    renamed = key.update(_CTX, name=UpdateAction.change_to(MCPKeyName("Desktop")))
    unchanged = key.update(_CTX, name=UpdateAction.do_nothing())

    assert renamed.name == MCPKeyName("Desktop")
    assert renamed.key_hash == key.key_hash
    assert unchanged.name == MCPKeyName("Laptop")


def test_the_summary_leaves_the_secret_out() -> None:
    """The name, the last four characters and whether it is archived."""
    key = _key(KeySecretPlain.generate())

    assert key.summary == MCPKeySummary(
        ref_id=EntityId("5"),
        name=MCPKeyName("Laptop"),
        last_four_digits=key.last_four_digits,
        archived=False,
    )
