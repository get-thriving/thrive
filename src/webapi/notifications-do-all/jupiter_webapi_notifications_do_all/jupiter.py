"""The Notifications WebAPI cron."""

import asyncio
import sys

import jupiter.core
from google.cloud import storage
from jupiter.core.apps.crm.crm import CRM, CrmDeploymentContext
from jupiter.core.apps.crm.impl.noop import NoOpCRM
from jupiter.core.apps.crm.impl.postgres.indexing_storage_engine import (
    PostgresCRMIndexingStorageEngine,
)
from jupiter.core.apps.crm.impl.resend import ResendCRM
from jupiter.core.apps.crm.impl.sqlite.indexing_storage_engine import (
    SqliteCRMIndexingStorageEngine,
)
from jupiter.core.apps.crm.indexing_storage_engine import CRMIndexingStorageEngine
from jupiter.core.auth.sub.email_verification.impl.noop import NoOpEmailSender
from jupiter.core.backend_blend import (
    JupiterCrmBackend,
    JupiterTelemetry,
    JupiterWebApiImageStore,
    JupiterWebApiSearchBackend,
    JupiterWebApiStorageEngine,
)
from jupiter.core.commerce.impl.noop_stripe_client import NoopStripeClient
from jupiter.core.common.sub.images.image_store import ImageStore
from jupiter.core.common.sub.images.impl.gcs import GcsImageStore
from jupiter.core.common.sub.images.impl.local import LocalImageStore
from jupiter.core.common.sub.locations.resolver.impl.noop import NoOpLocationResolver
from jupiter.core.common.sub.search.impl.algolia.storage_engine import (
    AlgoliaSearchStorageEngine,
    AlgoliaSearchStorageEngineConfig,
)
from jupiter.core.common.sub.search.impl.postgres.indexing_storage_engine import (
    PostgresSearchIndexingStorageEngine,
)
from jupiter.core.common.sub.search.impl.postgres.storage_engine import (
    PostgresSearchStorageEngine,
)
from jupiter.core.common.sub.search.impl.sqlite.indexing_storage_engine import (
    SqliteSearchIndexingStorageEngine,
)
from jupiter.core.common.sub.search.impl.sqlite.storage_engine import (
    SqliteSearchStorageEngine,
)
from jupiter.core.common.sub.search.indexing_storage_engine import (
    SearchIndexingStorageEngine,
)
from jupiter.core.common.sub.search.storage_engine import SearchStorageEngine
from jupiter.core.config import JupiterPorts, build_global_properties
from jupiter.core.infra.telemetry.sentry.jupiter_sentry_telemetry import (
    JupiterSentryTelemetry,
)
from jupiter.core.notifications.impl.apple_push import ApplePush
from jupiter.core.notifications.impl.firebase_push import FirebasePush
from jupiter.core.notifications.impl.push_notification_sender import (
    PushNotificationSender,
)
from jupiter.core.notifications.impl.web_push import WebPush
from jupiter.core.notifications.impl.web_push_key import WebPushKey
from jupiter.core.notifications.use_case.do_all import (
    NotificationsDoAllUseCase,
)
from jupiter.framework.concepts.standard import ModuleExplorerConceptRegistry
from jupiter.framework.mutation_inovcation.recorders.impl.postgres import (
    PostgresMutationInvocationStorageEngine,
)
from jupiter.framework.mutation_inovcation.recorders.impl.sqlite import (
    SqliteMutationInvocationStorageEngine,
)
from jupiter.framework.mutation_inovcation.recorders.persistent import (
    MutationInvocationStorageEngine,
    PersistentMutationInvocationRecorder,
)
from jupiter.framework.realm.standard import ModuleExplorerRealmCodecRegistry
from jupiter.framework.storage.postgres.connection import PostgresConnection
from jupiter.framework.storage.postgres.storage_engine import (
    PostgresDomainStorageEngine,
)
from jupiter.framework.storage.repository import DomainStorageEngine
from jupiter.framework.storage.sqlite.connection import SqliteConnection
from jupiter.framework.storage.sqlite.storage_engine import (
    SqliteDomainStorageEngine,
)
from jupiter.framework.telemetry.local.local import LocalTelemetry
from jupiter.framework.telemetry.telemetry import Telemetry
from jupiter.framework.time_provider import CronRunTimeProvider
from rich import print as rich_print

import jupiter_webapi_notifications_do_all.config
import jupiter_webapi_notifications_do_all.exceptions
from jupiter_webapi_notifications_do_all.config import (
    JupiterExceptionHandler,
    JupiterWebApiCronForm,
    build_web_api_properties,
)


async def main() -> None:
    """Application main function."""
    global_properties = build_global_properties()
    service_properties = build_web_api_properties(global_properties)

    # Telemetry comes before anything else is built, so a failure in the rest of
    # the startup is reported too (ADR 0026).
    telemetry: Telemetry
    if service_properties.telemetry == JupiterTelemetry.SENTRY:
        telemetry = JupiterSentryTelemetry(
            global_properties,
            service_properties.sentry_dsn,
            service="webapi-notifications-do-all",
        )
    else:
        telemetry = LocalTelemetry()
    telemetry.prepare()

    realm_codec_registry = ModuleExplorerRealmCodecRegistry.build_from_module_root(
        jupiter.core
    )
    concept_registry = ModuleExplorerConceptRegistry.build_from_module_root(
        jupiter.core
    )
    cron_run_time_provider = CronRunTimeProvider()

    sqlite_connection = SqliteConnection(
        SqliteConnection.Config(
            service_properties.sqlite_db_url,
            service_properties.alembic_ini_path,
            service_properties.alembic_migrations_path,
        ),
    )

    postgres_connection = PostgresConnection(
        PostgresConnection.Config(
            service_properties.postgres_db_url,
            service_properties.alembic_ini_path,
            service_properties.alembic_migrations_path,
        ),
    )

    mutation_invocation_storage_engine: MutationInvocationStorageEngine
    if service_properties.storage_engine == JupiterWebApiStorageEngine.SQLITE:
        mutation_invocation_storage_engine = SqliteMutationInvocationStorageEngine(
            realm_codec_registry, sqlite_connection
        )
    else:
        mutation_invocation_storage_engine = PostgresMutationInvocationStorageEngine(
            realm_codec_registry, postgres_connection
        )

    invocation_recorder = PersistentMutationInvocationRecorder(
        storage_engine=mutation_invocation_storage_engine,
    )

    domain_storage_engine: DomainStorageEngine
    if service_properties.storage_engine == JupiterWebApiStorageEngine.SQLITE:
        domain_storage_engine = SqliteDomainStorageEngine.build_from_module_root(
            realm_codec_registry, sqlite_connection, jupiter.core
        )
    else:
        domain_storage_engine = PostgresDomainStorageEngine.build_from_module_root(
            realm_codec_registry, postgres_connection, jupiter.core
        )

    search_storage_engine: SearchStorageEngine
    if service_properties.search_backend == JupiterWebApiSearchBackend.ALGOLIA:
        search_storage_engine = AlgoliaSearchStorageEngine(
            realm_codec_registry,
            AlgoliaSearchStorageEngineConfig(
                app_id=service_properties.algolia_app_id,
                write_api_key=service_properties.algolia_write_api_key,
                universe=global_properties.universe,
                env=global_properties.env,
                instance=global_properties.instance,
            ),
        )
    elif service_properties.storage_engine == JupiterWebApiStorageEngine.SQLITE:
        search_storage_engine = SqliteSearchStorageEngine(
            realm_codec_registry, sqlite_connection
        )
    else:
        search_storage_engine = PostgresSearchStorageEngine(
            realm_codec_registry, postgres_connection
        )

    search_indexing_storage_engine: SearchIndexingStorageEngine
    if service_properties.storage_engine == JupiterWebApiStorageEngine.SQLITE:
        search_indexing_storage_engine = SqliteSearchIndexingStorageEngine(
            realm_codec_registry, sqlite_connection
        )
    else:
        search_indexing_storage_engine = PostgresSearchIndexingStorageEngine(
            realm_codec_registry, postgres_connection
        )

    crm_indexing_storage_engine: CRMIndexingStorageEngine
    if service_properties.storage_engine == JupiterWebApiStorageEngine.SQLITE:
        crm_indexing_storage_engine = SqliteCRMIndexingStorageEngine(
            realm_codec_registry, sqlite_connection
        )
    else:
        crm_indexing_storage_engine = PostgresCRMIndexingStorageEngine(
            realm_codec_registry, postgres_connection
        )

    deployment = CrmDeploymentContext(
        universe=global_properties.universe,
        env=global_properties.env,
        instance=global_properties.instance,
    )
    crm: CRM
    if global_properties.crm_backend == JupiterCrmBackend.RESEND:
        crm = ResendCRM(
            api_key=service_properties.resend_api_key,
            deployment=deployment,
        )
    else:
        crm = NoOpCRM(deployment=deployment)

    email_sender = NoOpEmailSender(env=global_properties.env)

    image_store: ImageStore
    if service_properties.image_store.backend == JupiterWebApiImageStore.GCS:
        image_store = GcsImageStore(
            storage.Client.from_service_account_info(
                service_properties.image_store.gcs_credentials
            ),
            service_properties.image_store.gcs_buckets,
            global_properties.instance,
        )
    else:
        image_store = LocalImageStore(
            service_properties.image_store.local_root, global_properties.instance
        )

    location_resolver = NoOpLocationResolver()

    # The config refuses to start without push, so there is always something to send with.
    apple_push = (
        ApplePush(
            service_properties.notification_sender.apple_push_key,
            service_properties.notification_sender.apple_bundle_id,
            cron_run_time_provider,
            is_sandbox=service_properties.notification_sender.apple_is_sandbox,
        )
        if service_properties.notification_sender.apple_push_key is not None
        else None
    )
    firebase_push = (
        FirebasePush(
            service_properties.notification_sender.firebase_account,
            cron_run_time_provider,
        )
        if service_properties.notification_sender.firebase_account is not None
        else None
    )
    notification_sender = PushNotificationSender(
        WebPush(
            WebPushKey.from_base64url(
                service_properties.notification_sender.web_push_private_key
            ),
            service_properties.notification_sender.web_push_contact,
            cron_run_time_provider,
        ),
        apple_push,
        firebase_push,
    )

    ports = JupiterPorts(
        domain_storage_engine=domain_storage_engine,
        search_storage_engine=search_storage_engine,
        search_indexing_storage_engine=search_indexing_storage_engine,
        crm_indexing_storage_engine=crm_indexing_storage_engine,
        crm=crm,
        email_sender=email_sender,
        stripe_client=NoopStripeClient(),
        image_store=image_store,
        location_resolver=location_resolver,
        notification_sender=notification_sender,
    )

    cron_app_form = JupiterWebApiCronForm.build_from_module_root(
        ports,
        global_properties,
        service_properties,
        cron_run_time_provider,
        realm_codec_registry,
        concept_registry,
        invocation_recorder,
        NotificationsDoAllUseCase,
        JupiterExceptionHandler,
        service_properties.execution_mode,
        jupiter_webapi_notifications_do_all.exceptions,
    )

    rich_print("=" * 80)
    rich_print("Starting Jupiter WebAPI cron (Notifications):")
    rich_print(f"  Version: {global_properties.version}")
    rich_print(f"  Universe: {global_properties.universe}")
    rich_print(f"  Environment: {global_properties.env}")
    rich_print(f"  Instance: {global_properties.instance}")
    rich_print(f"  Hosting: {global_properties.hosting}")
    rich_print(f"  Execution mode: {service_properties.execution_mode.value}")
    rich_print("-" * 80)
    rich_print("Component Classes:")
    rich_print(f"  Telemetry: {telemetry.__class__.__name__}")
    rich_print(
        "  Mutation Invocation Storage Engine: "
        f"{mutation_invocation_storage_engine.__class__.__name__}"
    )
    rich_print(f"  Invocation Recorder: {invocation_recorder.__class__.__name__}")
    rich_print(f"  Domain Storage Engine: {domain_storage_engine.__class__.__name__}")
    rich_print(f"  Search Storage Engine: {search_storage_engine.__class__.__name__}")
    rich_print(
        f"  Search Indexing Storage Engine: {search_indexing_storage_engine.__class__.__name__}"
    )
    rich_print(
        f"  CRM Indexing Storage Engine: {crm_indexing_storage_engine.__class__.__name__}"
    )
    rich_print(f"  CRM: {crm.__class__.__name__}")
    rich_print(f"  Email Sender: {email_sender.__class__.__name__}")
    rich_print(f"  Image Store: {image_store.__class__.__name__}")
    rich_print(f"  Location Resolver: {location_resolver.__class__.__name__}")
    rich_print(f"  Notification Sender: {notification_sender.__class__.__name__}")
    rich_print("=" * 80)

    try:
        await cron_app_form.run(sys.argv)
    finally:
        if service_properties.storage_engine == JupiterWebApiStorageEngine.SQLITE:
            try:
                await sqlite_connection.dispose()
            finally:
                pass
        else:
            try:
                await postgres_connection.dispose()
            finally:
                pass
        try:
            await search_storage_engine.close()
        finally:
            pass
        try:
            await crm.close()
        finally:
            pass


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
