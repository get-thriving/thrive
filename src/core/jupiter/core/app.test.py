"""Tests for the apps, their components and versions."""

import pytest
from jupiter.core.app import (
    AppComponent,
    AppCore,
    AppDistribution,
    AppDistributionState,
    AppPlatform,
    AppShell,
    AppVersion,
)
from jupiter.core.testing.codecs import read, stored, stored_and_read_back
from jupiter.framework.errors import InputValidationError
from jupiter.framework.value import EnumValue


def test_the_app_component() -> None:
    """The interactive app is `App`."""
    app = AppComponent.app()

    assert app.is_app()
    assert str(app) == "App"
    assert app.value == "App"


@pytest.mark.parametrize("name", ["GenDo", "Gc", "A1"])
def test_a_camel_case_component_is_accepted(name: str) -> None:
    """Such as the use case a cron runs."""
    component = AppComponent(name)

    assert not component.is_app()
    assert str(component) == name


@pytest.mark.parametrize("name", ["", "genDo", "Gen-Do", "Gen Do", "1Gen"])
def test_a_component_that_is_not_camel_case_is_refused(name: str) -> None:
    """CamelCase or App."""
    with pytest.raises(InputValidationError, match="Invalid app component"):
        AppComponent(name)


def test_a_component_is_named_after_its_use_case() -> None:
    """Without the `UseCase` at the end."""
    assert AppComponent.from_use_case_class_name("GenDoUseCase") == AppComponent(
        "GenDo"
    )


def test_a_use_case_class_must_end_in_use_case() -> None:
    """Else it is not a use case."""
    with pytest.raises(InputValidationError, match="must end with 'UseCase'"):
        AppComponent.from_use_case_class_name("GenDo")


def test_a_component_goes_to_the_database_and_back() -> None:
    """As its name, read without the spaces around it."""
    component = AppComponent("GenDo")

    assert stored(component) == "GenDo"
    assert stored_and_read_back(component) == component
    assert read(AppComponent, " GenDo ") == component


def test_a_version_has_a_major_version() -> None:
    """The first number."""
    version = AppVersion("12.3.4")

    assert version.major_version == 12
    assert str(version) == "12.3.4"


@pytest.mark.parametrize("raw", ["", "1", "1.2", "1.2.3.4", "1.2.x", "v1.2.3"])
def test_a_version_that_is_not_x_y_z_is_refused(raw: str) -> None:
    """Three numbers, with dots between."""
    with pytest.raises(InputValidationError, match="Invalid version"):
        AppVersion(raw)


@pytest.mark.parametrize(
    "enum_type",
    [AppCore, AppShell, AppPlatform, AppDistribution, AppDistributionState],
)
def test_each_enum_goes_to_the_database_and_back(enum_type: type[EnumValue]) -> None:
    """As its value."""
    for member in enum_type:
        assert stored(member) == member.value
        assert stored_and_read_back(member) is member
