"""The global properties of the instance the unit tests run against."""

import dataclasses
from typing import Any

from jupiter.core.app import AppVersion
from jupiter.core.backend_blend import (
    JupiterAuthProvider,
    JupiterCommerceBackend,
    JupiterCrmBackend,
    JupiterEmailVerificationStrategy,
    JupiterLocationResolver,
    JupiterNotificationsBackend,
    JupiterTelemetry,
)
from jupiter.core.common.url_path import UrlPath
from jupiter.core.config import JupiterGlobalProperties
from jupiter.core.env import Env
from jupiter.core.hosting import Hosting
from jupiter.core.instance import Instance
from jupiter.core.universe import Universe


def make_global_properties(**overrides: Any) -> JupiterGlobalProperties:
    """A local development instance, with every way of signing up open.

    It sells nothing, sends nothing and resolves nothing: the third parties are
    all the no-op ones. Pass any field to change it, as in `hosting=...`.
    """
    properties = JupiterGlobalProperties(
        public_name="Thrive",
        description="Thrive under test",
        universe=Universe("dev"),
        hosting=Hosting.LOCAL,
        env=Env.LOCAL,
        instance=Instance("unit-tests"),
        version=AppVersion("1.3.3"),
        auth_provider=JupiterAuthProvider.LOCAL,
        email_verification_strategy=JupiterEmailVerificationStrategy.NONE,
        telemetry=JupiterTelemetry.LOCAL,
        crm_backend=JupiterCrmBackend.NOOP,
        commerce_backend=JupiterCommerceBackend.NOOP,
        notifications_backend=JupiterNotificationsBackend.PUSH,
        location_resolver=JupiterLocationResolver.NOOP,
        webui_invite_path=UrlPath("/app/lifecycle/init/local/create-user-invite"),
        license_signing_key=None,
        trusted_public_keys={},
    )
    return dataclasses.replace(properties, **overrides)
