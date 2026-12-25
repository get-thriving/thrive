"""Tests for email addresses."""

import jupiter.core
import pytest
from jupiter.core.application.use_case.init_create_user_local import (
    InitCreateUserLocalArgs,
)
from jupiter.core.common.email_address import EmailAddress
from jupiter.framework.errors import InputValidationError, MultiInputValidationError
from jupiter.framework.realm.realm import CliRealm, DatabaseRealm, Realm, WebRealm
from jupiter.framework.realm.standard import ModuleExplorerRealmCodecRegistry

# A password the sign-up form accepts, made up for the test.
_PASSWORD = "a-long-password"  # nosec B105


@pytest.fixture(scope="module")
def realm_codec_registry() -> ModuleExplorerRealmCodecRegistry:
    """The codecs as the services have them."""
    return ModuleExplorerRealmCodecRegistry.build_from_module_root(jupiter.core)


@pytest.mark.parametrize("realm", [WebRealm, CliRealm, DatabaseRealm])
@pytest.mark.parametrize(
    "address", ["ada@example.com", "a@b.co", "ada@k.k.museum", "ada@почта.рф"]
)
def test_an_address_that_can_exist_is_accepted(
    realm_codec_registry: ModuleExplorerRealmCodecRegistry,
    realm: type[Realm],
    address: str,
) -> None:
    """Short ones and international ones included."""
    decoder = realm_codec_registry.get_decoder(EmailAddress, realm)
    assert decoder.decode(address) == EmailAddress(address)


@pytest.mark.parametrize("realm", [WebRealm, CliRealm])
@pytest.mark.parametrize("address", ["k@k.k", "ada@example.c", "ada", "ada@localhost"])
def test_an_address_that_cannot_exist_is_refused_from_people(
    realm_codec_registry: ModuleExplorerRealmCodecRegistry,
    realm: type[Realm],
    address: str,
) -> None:
    """No top-level domain has a single letter, on top of what is malformed."""
    with pytest.raises(InputValidationError):
        realm_codec_registry.get_decoder(EmailAddress, realm).decode(address)


def test_an_address_from_before_the_check_can_still_be_read(
    realm_codec_registry: ModuleExplorerRealmCodecRegistry,
) -> None:
    """Or the account that has it could not be loaded."""
    decoder = realm_codec_registry.get_decoder(EmailAddress, DatabaseRealm)
    assert decoder.decode("k@k.k") == EmailAddress("k@k.k")


def test_no_one_signs_up_with_an_address_that_cannot_exist(
    realm_codec_registry: ModuleExplorerRealmCodecRegistry,
) -> None:
    """The arguments of a use case hold their addresses to it, with nothing to call."""
    decoder = realm_codec_registry.get_decoder(InitCreateUserLocalArgs, WebRealm)
    with pytest.raises(MultiInputValidationError, match="user_email_address.*no '.k'"):
        decoder.decode(
            {
                "user_email_address": "k@k.k",
                "user_name": "Kay",
                "auth_password": _PASSWORD,
                "auth_password_repeat": _PASSWORD,
            }
        )


def test_is_ordered_by_its_text() -> None:
    """And is compared only with its own kind."""
    assert EmailAddress("a@example.com") < EmailAddress("b@example.com")
    with pytest.raises(Exception, match="Cannot compare"):
        assert EmailAddress("a@example.com") < "b@example.com"
