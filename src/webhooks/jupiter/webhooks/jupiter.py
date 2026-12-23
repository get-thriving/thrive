"""The Jupiter webhooks service."""

# Wiring (ADR 0027): builds the webhooks service from its config and serves it.

import asyncio

from jupiter.core.backend_blend import JupiterTelemetry
from jupiter.core.config import build_global_properties
from jupiter.core.infra.telemetry.sentry.jupiter_sentry_telemetry import (
    JupiterSentryTelemetry,
)
from jupiter.framework.telemetry.local.local import LocalTelemetry
from jupiter.framework.telemetry.telemetry import Telemetry
from jupiter.webhooks.config import (
    JupiterWebhooksPorts,
    JupiterWebhooksService,
    build_webhooks_properties,
)
from jupiter.webhooks.stripe_webhook import StripeWebhook
from jupiter.webhooks.webapi_client import WebApiClient
from rich import print as rich_print


async def main() -> None:
    """Application main function."""
    global_properties = build_global_properties()
    service_properties = build_webhooks_properties()

    # Telemetry comes before anything else is built, so a failure in the rest of
    # the startup is reported too (ADR 0026). A server that keeps running, so it
    # sends a canary and checks in while it lives.
    telemetry: Telemetry
    if global_properties.telemetry == JupiterTelemetry.SENTRY:
        telemetry = JupiterSentryTelemetry(
            global_properties,
            service_properties.sentry_dsn,
            service="webhooks",
            long_running=True,
            traces_sample_rate=service_properties.sentry_traces_sample_rate,
            # Third parties are not told: they would learn our trace ids and the
            # release.
            trace_propagation_targets=(service_properties.webapi_url,),
        )
    else:
        telemetry = LocalTelemetry()
    telemetry.prepare()

    ports = JupiterWebhooksPorts(
        webapi_client=WebApiClient(service_properties.webapi_url)
    )

    webhooks_service = JupiterWebhooksService.build(
        ports,
        global_properties,
        service_properties,
        StripeWebhook,
    )

    rich_print("=" * 80)
    rich_print("Starting the Jupiter webhooks service")
    rich_print(f"  Universe: {global_properties.universe}")
    rich_print(f"  Environment: {global_properties.env}")
    rich_print(f"  Instance: {global_properties.instance}")
    rich_print(f"  Hosting: {global_properties.hosting}")
    rich_print(f"  WebAPI: {service_properties.webapi_url}")

    await webhooks_service.run()


def sync_main() -> None:
    """Run the main function synchronously."""
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        # How watchfiles stops the service to reload it on a change, and how a
        # person stops it. Uvicorn finishes shutting down and then raises the
        # signal again, which is no error to print a traceback for.
        pass


if __name__ == "__main__":
    sync_main()
