"""Tests for what a provider of telemetry must do."""

from jupiter.framework.telemetry.telemetry import Telemetry


def test_a_telemetry_provider_prepares_itself() -> None:
    """That is all it must do."""
    assert Telemetry.__abstractmethods__ == {"prepare"}
