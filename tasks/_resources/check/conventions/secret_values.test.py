"""Every secret that can reach the event store is masked there.

Mutation arguments and entity events are written through the event store realm,
which falls back to the database codec of a value that has none of its own. For a
secret that would put a plain token, a hash or a ciphertext in the mutation
records, so every secret value either has an event store encoder of its own, which
writes a mask, or none at all, so that recording it fails loudly.
"""

import importlib
import pkgutil
from collections.abc import Iterator
from typing import get_args

import jupiter.core
import pytest
from jupiter.core.testing.world import realm_codec_registry
from jupiter.framework.realm.realm import (
    EncoderNotFoundError,
    EventStoreRealm,
    RealmEncoder,
)
from jupiter.framework.value import SecretValue


def _subclasses(cls: type) -> Iterator[type]:
    for sub in cls.__subclasses__():
        yield sub
        yield from _subclasses(sub)


def _secret_values() -> list[type[SecretValue]]:
    for module in pkgutil.walk_packages(jupiter.core.__path__, "jupiter.core."):
        if ".testing" not in module.name:
            importlib.import_module(module.name)
    return sorted(
        {
            cls
            for cls in _subclasses(SecretValue)
            if cls.__module__.startswith("jupiter.core.")
        },
        key=lambda cls: cls.__name__,
    )


def _realm_of(encoder: RealmEncoder) -> object:  # type: ignore[type-arg]
    for base in getattr(type(encoder), "__orig_bases__", ()):
        args = get_args(base)
        if len(args) == 2:
            return args[1]
    return None


def test_there_are_secret_values() -> None:
    """So the check below checks something."""
    assert len(_secret_values()) > 10


@pytest.mark.parametrize("secret", _secret_values(), ids=lambda cls: cls.__name__)
def test_a_secret_is_masked_in_the_event_store(secret: type[SecretValue]) -> None:
    """By an encoder of its own, not the database one."""
    try:
        encoder = realm_codec_registry().get_encoder(secret, EventStoreRealm)
    except EncoderNotFoundError:
        return
    assert _realm_of(encoder) is EventStoreRealm, (
        f"{secret.__name__} reaches the event store through "
        f"{type(encoder).__name__}: give it an event store encoder that masks it"
    )
