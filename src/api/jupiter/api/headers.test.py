"""Tests for the headers the API sends and answers with."""

from jupiter.api.headers import (
    ENV_HEADER,
    HOSTING_HEADER,
    INSTANCE_HEADER,
    UNIVERSE_HEADER,
    VERSION_HEADER,
    build_frontdoor_header,
    build_response_headers,
)
from jupiter.core.testing.global_properties import make_global_properties


def test_the_response_headers_say_which_instance_answered() -> None:
    """Universe, environment, instance, hosting and version, as the config has them."""
    properties = make_global_properties()

    assert build_response_headers(properties) == {
        UNIVERSE_HEADER: "dev",
        ENV_HEADER: "local",
        INSTANCE_HEADER: "unit-tests",
        HOSTING_HEADER: "local",
        VERSION_HEADER: str(properties.version),
    }


def test_the_front_door_is_the_api_at_this_version() -> None:
    """The WebAPI is told the requests come from the API, at its version."""
    properties = make_global_properties()

    assert build_frontdoor_header(properties) == f"{properties.version}:api:api:api"
