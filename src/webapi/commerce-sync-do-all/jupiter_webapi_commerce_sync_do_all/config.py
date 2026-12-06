"""Configuration for the Commerce sync WebAPI cron."""

import abc
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Generic, TypeVar, Union, cast

from jupiter.core.backend_blend import (
    JupiterCommerceBackend,
    JupiterCrmBackend,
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
from jupiter.framework.appform.cron.appform import Cron
from jupiter.framework.appform.cron.exception import CronExceptionHandler
from jupiter.framework.appform.cron.execution_mode import CronExecutionMode
from jupiter.framework.service_properties import ServiceProperties
from jupiter.framework.sqlalchemy_async_url import normalized_async_sqlalchemy_db_url

_ExceptionT = TypeVar("_ExceptionT", bound=Exception)


@dataclass(frozen=True)
class JupiterWebApiProperties(ServiceProperties):
    """Properties of a Jupiter WebAPI cron process."""

    storage_engine: JupiterWebApiStorageEngine
    telemetry: JupiterTelemetry
    search_backend: JupiterWebApiSearchBackend
    image_store: ImageStoreProperties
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
    stripe_api_key: str

    @property
    def sync_sqlite_db_url(self) -> str:
        """A safe sync version of the Sqlite DB url."""
        return self.sqlite_db_url.replace("sqlite+aiosqlite", "sqlite+pysqlite")


def build_web_api_properties(
    global_properties: JupiterGlobalProperties,
) -> JupiterWebApiProperties:
    """Build cron service properties from the environment."""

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

    service_config_path = find_up_the_dir_tree("Config.project")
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
    stripe_api_key = cast(str, os.getenv("STRIPE_API_KEY"))
    storage_engine = JupiterWebApiStorageEngine(
        cast(str, os.getenv("WEBAPI_STORAGE_ENGINE"))
    )
    telemetry = JupiterTelemetry(cast(str, os.getenv("TELEMETRY")))
    search_backend = JupiterWebApiSearchBackend(cast(str, os.getenv("WEBAPI_SEARCH")))
    crm_backend = JupiterCrmBackend(cast(str, os.getenv("CRM")))
    execution_mode = CronExecutionMode(
        cast(str, os.getenv("WEBAPI_CRON_EXECUTION_MODE"))
    )

    # This cron is what hosted commerce runs hourly, so it has nothing to do
    # without Stripe, and refuses to start rather than quietly syncing nothing.
    if global_properties.commerce_backend != JupiterCommerceBackend.STRIPE:
        raise Exception("The commerce sync cron needs COMMERCE=stripe")
    if not stripe_api_key:
        raise Exception("STRIPE_API_KEY is required when COMMERCE=stripe")

    if not alembic_ini_path.is_absolute():
        alembic_ini_path = find_up_the_dir_tree(alembic_ini_path)
    if not alembic_migrations_path.is_absolute():
        alembic_migrations_path = find_up_the_dir_tree(alembic_migrations_path)

    return JupiterWebApiProperties(
        storage_engine=storage_engine,
        telemetry=telemetry,
        search_backend=search_backend,
        image_store=ImageStoreProperties.from_env(),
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
        stripe_api_key=stripe_api_key,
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
