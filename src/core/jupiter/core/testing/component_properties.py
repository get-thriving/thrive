"""What a use case is told it is called from, in a test."""

from jupiter.core.app import (
    AppCore,
    AppDistribution,
    AppPlatform,
    AppShell,
    AppVersion,
)
from jupiter.core.config import JupiterComponentProperties


def make_component_properties() -> JupiterComponentProperties:
    """The web app, in a browser."""
    return JupiterComponentProperties.for_app(
        core=AppCore.WEBUI,
        the_shell=AppShell.BROWSER,
        platform=AppPlatform.DESKTOP_MACOS,
        distribution=AppDistribution.WEB,
        version=AppVersion("1.3.3"),
    )
