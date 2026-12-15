"""The webhooks service configuration."""

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Union, cast

import dotenv
from jupiter.core.config import JupiterGlobalProperties
from jupiter.framework.ports import Ports
from jupiter.framework.service.webhook.service import WebhookService
from jupiter.framework.service_properties import ServiceProperties
from jupiter.webhooks.webapi_client import WebApiClient


@dataclass(frozen=True)
class JupiterWebhooksPorts(Ports):
    """The ports for the Jupiter webhooks service."""

    webapi_client: WebApiClient


@dataclass(frozen=True)
class JupiterWebhooksProperties(ServiceProperties):
    """The properties for the Jupiter webhooks service."""

    host: str
    port: int
    sentry_dsn: str
    sentry_traces_sample_rate: float
    webapi_url: str


def build_webhooks_properties() -> JupiterWebhooksProperties:
    """Build the webhooks properties from the environment."""

    def find_up_the_dir_tree(partial_path: Union[str, Path]) -> Path:
        last_here = None
        right_here = Path(os.path.relpath(__file__)).parent

        while True:
            if last_here == right_here:
                raise Exception(f"Critical error - missing config file {partial_path}")

            config_file = right_here / partial_path
            if config_file.exists():
                return config_file

            last_here = right_here
            right_here = right_here.parent

    project_config_path = find_up_the_dir_tree("Config.project")
    dotenv.load_dotenv(dotenv_path=project_config_path, verbose=True)

    host = cast(str, os.getenv("HOST"))
    port = int(cast(str, os.getenv("PORT")))
    sentry_dsn = cast(str, os.getenv("SENTRY_DSN"))
    sentry_traces_sample_rate = float(cast(str, os.getenv("SENTRY_TRACES_SAMPLE_RATE")))
    webapi_server_host = cast(str, os.getenv("WEBAPI_SERVER_HOST"))
    webapi_server_port = int(cast(str, os.getenv("WEBAPI_SERVER_PORT")))
    webapi_url = f"http://{webapi_server_host}:{webapi_server_port}"

    return JupiterWebhooksProperties(
        host=host,
        port=port,
        sentry_dsn=sentry_dsn,
        sentry_traces_sample_rate=sentry_traces_sample_rate,
        webapi_url=webapi_url,
    )


class JupiterWebhooksService(
    WebhookService[
        JupiterWebhooksPorts, JupiterGlobalProperties, JupiterWebhooksProperties
    ]
):
    """The Jupiter webhooks service."""

    @property
    def description(self) -> str:
        """The description of the service."""
        return "The Jupiter webhooks service"

    @property
    def version(self) -> str:
        """The version of the service."""
        return str(self._global_properties.version)

    @property
    def host(self) -> str:
        """The host of the service."""
        return self._service_properties.host

    @property
    def port(self) -> int:
        """The port of the service."""
        return self._service_properties.port
