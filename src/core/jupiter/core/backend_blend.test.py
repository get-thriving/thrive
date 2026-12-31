"""Tests for the backends a Thrive instance is composed of (ADR 0008)."""

from pathlib import Path

import pytest
from jupiter.core.backend_blend import (
    JupiterAuthProvider,
    JupiterCommerceBackend,
    JupiterCrmBackend,
    JupiterEmailVerificationStrategy,
    JupiterLocationResolver,
    JupiterNotificationsBackend,
    JupiterTelemetry,
    JupiterWebApiEmailSender,
    JupiterWebApiImageStore,
    JupiterWebApiSearchBackend,
    JupiterWebApiStorageEngine,
)
from jupiter.core.testing.codecs import stored_and_read_back
from jupiter.framework.value import EnumValue

_BLENDS: dict[type[EnumValue], set[str]] = {
    JupiterAuthProvider: {"local-google-apple", "local"},
    JupiterEmailVerificationStrategy: {"none", "verify"},
    JupiterCrmBackend: {"resend", "noop"},
    JupiterTelemetry: {"sentry", "local"},
    JupiterCommerceBackend: {"stripe", "noop"},
    JupiterNotificationsBackend: {"push", "noop"},
    JupiterLocationResolver: {"noop", "google-maps"},
    JupiterWebApiStorageEngine: {"sqlite", "postgres", "remote-postgres"},
    JupiterWebApiEmailSender: {"noop", "resend"},
    JupiterWebApiSearchBackend: {"sql", "algolia"},
    JupiterWebApiImageStore: {"local", "gcs"},
}


_CONFIG_GLOBAL = Path(__file__).resolve().parents[3] / "Config.global"

_CONFIG_KEYS: dict[str, type[EnumValue]] = {
    "AUTH_PROVIDER": JupiterAuthProvider,
    "EMAIL_VERIFICATION_STRATEGY": JupiterEmailVerificationStrategy,
    "TELEMETRY": JupiterTelemetry,
    "CRM": JupiterCrmBackend,
    "COMMERCE": JupiterCommerceBackend,
    "NOTIFICATIONS": JupiterNotificationsBackend,
    "WEBAPI_STORAGE_ENGINE": JupiterWebApiStorageEngine,
    "WEBAPI_SEARCH": JupiterWebApiSearchBackend,
    "WEBAPI_IMAGE_STORE": JupiterWebApiImageStore,
    "LOCATION_RESOLVER": JupiterLocationResolver,
    "WEBAPI_EMAIL_SENDER": JupiterWebApiEmailSender,
}


def test_the_defaults_in_the_global_config_are_values_of_their_blends() -> None:
    """Every blend has a default in `Config.global`, and it parses."""
    settings = dict(
        line.split("=", 1)
        for line in _CONFIG_GLOBAL.read_text().splitlines()
        if "=" in line and not line.startswith("#")
    )

    for key, blend in _CONFIG_KEYS.items():
        assert settings[key] in {m.value for m in blend}, key
    assert set(_CONFIG_KEYS.values()) == set(_BLENDS)


@pytest.mark.parametrize("blend", list(_BLENDS), ids=lambda b: b.__name__)
def test_each_blend_takes_the_values_the_config_names(
    blend: type[EnumValue],
) -> None:
    """`Config.global` and the instances' env vars spell them so."""
    assert {m.value for m in blend} == _BLENDS[blend]


@pytest.mark.parametrize(
    "member",
    [m for blend in _BLENDS for m in blend],
    ids=lambda m: f"{type(m).__name__}.{m.name}",
)
def test_goes_to_the_database_and_back(member: EnumValue) -> None:
    """Each value is read back as itself."""
    assert stored_and_read_back(member) is member


def test_a_value_names_its_backend() -> None:
    """The env var is read into the enum by its value."""
    assert JupiterWebApiStorageEngine("remote-postgres") is (
        JupiterWebApiStorageEngine.REMOTE_POSTGRES
    )
    with pytest.raises(ValueError, match="mysql"):
        JupiterWebApiStorageEngine("mysql")
