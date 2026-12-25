"""Codecs of Thrive's values, for their tests. See ADR 0027.

A value is stored the way its database codec writes it, and comes back the way
the decoder reads it. These go through the registry of all of Thrive's codecs,
as the storage does, so a test also checks the value has codecs at all.
"""

from typing import TypeVar

from jupiter.core.testing.world import realm_codec_registry
from jupiter.framework.realm.realm import DomainThing, Realm, RealmThing

_T = TypeVar("_T", bound=DomainThing)


def stored(value: DomainThing) -> RealmThing:
    """What the database gets for a value."""
    return realm_codec_registry().db_encode(value)


def read(value_type: type[_T], raw: RealmThing) -> _T:
    """A value, read from what the database has."""
    return realm_codec_registry().db_decode(value_type, raw)


def stored_and_read_back(value: _T) -> _T:
    """A value, stored and read again."""
    return read(type(value), stored(value))


def encoded_in(value: DomainThing, realm: type[Realm]) -> RealmThing:
    """What a realm other than the database gets for a value, the web say."""
    return realm_codec_registry().get_encoder(type(value), realm).encode(value)


def decoded_in(value_type: type[_T], raw: RealmThing, realm: type[Realm]) -> _T:
    """A value, read from what a realm other than the database sent."""
    return realm_codec_registry().get_decoder(value_type, realm).decode(raw)
