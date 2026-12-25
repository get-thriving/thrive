"""Tests for the id an OAuth client gives itself."""

import pytest
from jupiter.core.machine_access.sub.oauth_grant.client_id import OAuthClientId
from jupiter.core.testing.codecs import stored, stored_and_read_back
from jupiter.framework.errors import InputValidationError

_METADATA_URL = "https://claude.ai/oauth/client-metadata.json"


@pytest.mark.parametrize("raw", [_METADATA_URL, "x", "a" * 2048])
def test_a_client_id_is_visible_text_without_spaces(raw: str) -> None:
    """Often the URL of the client's metadata document."""
    client_id = OAuthClientId(raw)

    assert str(client_id) == raw
    assert stored(client_id) == raw
    assert stored_and_read_back(client_id) == client_id


@pytest.mark.parametrize("raw", ["", "a b", "a\tb", "a" * 2049, "caf\u00e9"])
def test_anything_else_is_not_a_client_id(raw: str) -> None:
    """Empty, with spaces, too long or not plain ASCII."""
    with pytest.raises(InputValidationError):
        OAuthClientId(raw)
