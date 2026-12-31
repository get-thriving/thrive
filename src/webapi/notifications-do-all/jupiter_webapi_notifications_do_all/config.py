"""Configuration for the Notifications WebAPI cron."""

import abc
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Generic, TypeVar, cast

from jupiter.core.backend_blend import (
    JupiterCrmBackend,
    JupiterNotificationsBackend,
    JupiterTelemetry,
    JupiterWebApiSearchBackend,
    JupiterWebApiStorageEngine,
)
from jupiter.core.common.sub.images.sub.image.image_store_properties import (
    ImageStoreProperties,
)
from jupiter.core.config import (
    JupiterComponentProperties,
    JupiterGlobalProperties,
    JupiterPorts,
    load_config_project_env,
)
from jupiter.core.notifications.notification_sender_properties import (
    NotificationSenderProperties,
)
from jupiter.framework.appform.cron.appform import Cron
from jupiter.framework.appform.cron.exception import CronExceptionHandler
from jupiter.framework.appform.cron.execution_mode import CronExecutionMode
from jupiter.framework.service_properties import ServiceProperties
from jupiter.framework.sqlalchemy_async_url import normalized_async_sqlalchemy_db_url
from jupiter.framework.utils.find_up_the_dir_tree import find_up_the_dir_tree

_ExceptionT = TypeVar("_ExceptionT", bound=Exception)


@dataclass(frozen=True)
class JupiterWebApiProperties(ServiceProperties):
    """Properties of a Jupiter WebAPI cron process."""

    storage_engine: JupiterWebApiStorageEngine
    telemetry: JupiterTelemetry
    search_backend: JupiterWebApiSearchBackend
    image_store: ImageStoreProperties
    notification_sender: NotificationSenderProperties
    crm_backend: JupiterCrmBackend
    execution_mode: CronExecutionMode
    sqlite_db_url: str
    postgres_db_url: str
    alembic_ini_path: Path
    alembic_migrations_path: Path
    auth_token_secret: str
    sentry_dsn: str
    resend_api_key: str
    algolia_app_id: str
    algolia_write_api_key: str

    @property
    def sync_sqlite_db_url(self) -> str:
        """A safe sync version of the Sqlite DB url."""
        return self.sqlite_db_url.replace("sqlite+aiosqlite", "sqlite+pysqlite")


def build_web_api_properties(
    global_properties: JupiterGlobalProperties,
) -> JupiterWebApiProperties:
    """Build cron service properties from the environment."""
    service_config_path = find_up_the_dir_tree(Path(__file__).parent, "Config.project")
    load_config_project_env(service_config_path)

    sqlite_db_url = normalized_async_sqlalchemy_db_url(
        os.getenv("SQLITE_DB_URL"),
        async_engine_scheme="sqlite+aiosqlite",
        label="SQLite",
    )
    postgres_db_raw = os.getenv("POSTGRES_DB_URL")
    if postgres_db_raw:
        postgres_db_url = normalized_async_sqlalchemy_db_url(
            postgres_db_raw,
            async_engine_scheme="postgresql+asyncpg",
            label="Postgres",
        )
    else:
        postgres_db_url = ""
    alembic_ini_path = Path(cast(str, os.getenv("ALEMBIC_INI_PATH")))
    alembic_migrations_path = Path(cast(str, os.getenv("ALEMBIC_MIGRATIONS_PATH")))
    auth_token_secret = cast(str, os.getenv("AUTH_TOKEN_SECRET"))
    sentry_dsn = cast(str, os.getenv("SENTRY_DSN"))
    resend_api_key = cast(str, os.getenv("RESEND_API_KEY", ""))
    algolia_app_id = cast(str, os.getenv("ALGOLIA_APP_ID"))
    algolia_write_api_key = cast(str, os.getenv("ALGOLIA_WRITE_API_KEY"))
    storage_engine = JupiterWebApiStorageEngine(
        cast(str, os.getenv("WEBAPI_STORAGE_ENGINE"))
    )
    telemetry = JupiterTelemetry(cast(str, os.getenv("TELEMETRY")))
    search_backend = JupiterWebApiSearchBackend(cast(str, os.getenv("WEBAPI_SEARCH")))
    crm_backend = JupiterCrmBackend(cast(str, os.getenv("CRM")))
    execution_mode = CronExecutionMode(
        cast(str, os.getenv("WEBAPI_CRON_EXECUTION_MODE"))
    )

    # Without this it would quietly write down nudges that nobody gets.
    if global_properties.notifications_backend != JupiterNotificationsBackend.PUSH:
        raise Exception("The notifications cron needs NOTIFICATIONS=push")

    if not alembic_ini_path.is_absolute():
        alembic_ini_path = find_up_the_dir_tree(Path(__file__).parent, alembic_ini_path)
    if not alembic_migrations_path.is_absolute():
        alembic_migrations_path = find_up_the_dir_tree(
            Path(__file__).parent, alembic_migrations_path
        )

    return JupiterWebApiProperties(
        storage_engine=storage_engine,
        telemetry=telemetry,
        search_backend=search_backend,
        image_store=ImageStoreProperties.from_env(),
        notification_sender=NotificationSenderProperties.from_env(
            global_properties.notifications_backend, global_properties.env
        ),
        crm_backend=crm_backend,
        execution_mode=execution_mode,
        sentry_dsn=sentry_dsn,
        sqlite_db_url=sqlite_db_url,
        postgres_db_url=postgres_db_url,
        alembic_ini_path=alembic_ini_path,
        alembic_migrations_path=alembic_migrations_path,
        auth_token_secret=auth_token_secret,
        resend_api_key=resend_api_key,
        algolia_app_id=algolia_app_id,
        algolia_write_api_key=algolia_write_api_key,
    )


class JupiterExceptionHandler(
    CronExceptionHandler[JupiterGlobalProperties, JupiterWebApiProperties, _ExceptionT],
    abc.ABC,
    Generic[_ExceptionT],
):
    """A Jupiter cron exception handler."""


class JupiterWebApiCronForm(
    Cron[
        JupiterPorts,
        JupiterGlobalProperties,
        JupiterWebApiProperties,
        JupiterComponentProperties,
    ]
):
    """A Jupiter WebAPI cron app form."""
