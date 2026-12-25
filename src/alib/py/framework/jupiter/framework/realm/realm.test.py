"""Tests for the realms and the codec registry interface."""

import pytest
from jupiter.framework.realm.realm import (
    PROVIDE_VIA_REGISTRY,
    CliRealm,
    DatabaseRealm,
    RealmDecoder,
    RealmThing,
    WebRealm,
    allowed_in_realm,
    only_in_realm,
)
from jupiter.framework.realm.standard import ModuleExplorerRealmCodecRegistry
from jupiter.framework.testing import sample
from jupiter.framework.testing.sample.genre import Genre
from jupiter.framework.value import CompositeValue, value


@value
class _Anywhere(CompositeValue):
    """A value with no limits."""

    the_value: str


@only_in_realm(WebRealm, CliRealm)
@value
class _OnlyOnScreen(CompositeValue):
    """A value that is never stored."""

    the_value: str


def test_a_thing_is_allowed_everywhere_by_default() -> None:
    """Most things go to every realm."""
    for realm in [DatabaseRealm, WebRealm, CliRealm]:
        assert allowed_in_realm(_Anywhere, realm)


def test_only_in_realm_limits_a_thing_to_those_realms() -> None:
    """A thing marked for some realms is kept out of the others."""
    assert allowed_in_realm(_OnlyOnScreen, WebRealm)
    assert allowed_in_realm(_OnlyOnScreen, CliRealm)
    assert not allowed_in_realm(_OnlyOnScreen, DatabaseRealm)


def test_realms_set_some_other_way_than_by_only_in_realm_are_refused() -> None:
    """The list of realms is the decorator's to set."""

    class _Mangled:
        pass

    setattr(_Mangled, "__allowed_realms", WebRealm)

    with pytest.raises(Exception, match="Invalid realms check"):
        allowed_in_realm(_Mangled, WebRealm)  # type: ignore[type-var]


def test_a_decoder_does_not_treat_a_missing_field_as_none() -> None:
    """Only decoders that say so forgive missing fields."""

    class _Decoder(RealmDecoder[_Anywhere, DatabaseRealm]):
        def decode(self, value: RealmThing) -> _Anywhere:
            return _Anywhere(str(value))

    assert not _Decoder().treat_missing_as_none


def test_db_encode_and_decode_go_through_the_database_codecs() -> None:
    """The shortcuts pick the codec by the thing's type."""
    registry = ModuleExplorerRealmCodecRegistry.build_from_module_root(sample)

    assert registry.db_encode(Genre.FICTION) == "fiction"
    assert registry.db_decode(Genre, "fiction") is Genre.FICTION


def test_the_placeholder_registry_cannot_be_used() -> None:
    """It stands in until the real registry is handed to a codec."""
    with pytest.raises(NotImplementedError):
        PROVIDE_VIA_REGISTRY.get_encoder(Genre, DatabaseRealm)
    with pytest.raises(NotImplementedError):
        PROVIDE_VIA_REGISTRY.get_decoder(Genre, DatabaseRealm)
    with pytest.raises(NotImplementedError):
        list(PROVIDE_VIA_REGISTRY.get_all_registered_types(Genre, DatabaseRealm))
