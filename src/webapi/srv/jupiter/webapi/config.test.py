"""Tests for the WebAPI's configuration: its properties, sessions and app form."""

import logging
from pathlib import Path
from types import SimpleNamespace
from typing import cast

import pytest
from fastapi import HTTPException, Response
from jupiter.core.app import AppCore, AppDistribution, AppPlatform, AppShell, AppVersion
from jupiter.core.backend_blend import (
    JupiterCommerceBackend,
    JupiterLocationResolver,
    JupiterWebApiStorageEngine,
)
from jupiter.core.config import (
    JupiterComponentProperties,
    JupiterGuestSession,
    JupiterLoggedInSession,
)
from jupiter.core.env import Env
from jupiter.core.notifications.impl.web_push_key import WebPushKey
from jupiter.core.testing.global_properties import make_global_properties
from jupiter.core.testing.world import (
    DEFAULT_PASSWORD,
    World,
    concept_registry,
    realm_codec_registry,
)
from jupiter.framework.auth.auth_token_ext import AuthTokenExt
from jupiter.framework.base.trace_id import TRACE_ID_HEADER
from jupiter.webapi import config
from jupiter.webapi.config import (
    ENV_HEADER,
    FRONTDOOR_HEADER,
    HOSTING_HEADER,
    INSTANCE_HEADER,
    UNIVERSE_HEADER,
    VERSION_HEADER,
    JupiterExceptionHandler,
    JupiterGuestMutationCommand,
    JupiterGuestReadonlyCommand,
    JupiterLoggedInMutationCommand,
    JupiterLoggedInReadonlyCommand,
    JupiterWebApiAppForm,
    _guest_session,
    _logged_in_session,
    build_web_api_properties,
)
from starlette.requests import Request

_ENV = {  # nosec B104, B105 - values the tests read back, no real secrets
    "HOST": "0.0.0.0",  # nosec B104 - a value the test reads back
    "PORT": "8010",
    "DOCS_INIT_WORKSPACE_URL": "https://docs.test/init",
    "SQLITE_DB_URL": "sqlite+aiosqlite:///jupiter.sqlite",
    "ALEMBIC_INI_PATH": "/abs/alembic.ini",
    "ALEMBIC_MIGRATIONS_PATH": "/abs/migrations",
    "AUTH_TOKEN_SECRET": "a-secret",
    "SENTRY_DSN": "",
    "SENTRY_TRACES_SAMPLE_RATE": "0.0",
    "ALGOLIA_APP_ID": "",
    "ALGOLIA_WRITE_API_KEY": "",
    "WEBAPI_STORAGE_ENGINE": "sqlite",
    "TELEMETRY": "local",
    "WEBAPI_SEARCH": "sql",
    "CRM": "noop",
    "GOOGLE_CLIENT_ID": "",
    "GOOGLE_CLIENT_SECRET": "",
    "GOOGLE_REFRESH_TOKEN_ENCRYPTION_KEY": "",
    "APPLE_TEAM_ID": "",
    "APPLE_KEY_ID": "",
    "APPLE_SERVICES_ID": "",
    "BUNDLE_ID": "com.example.thrive",
    "APPLE_PRIVATE_KEY": "",
    "APPLE_REFRESH_TOKEN_ENCRYPTION_KEY": "",
    "STRIPE_API_KEY": "",
    "STRIPE_WEBHOOK_SECRET": "",
    "WEB_PUSH_PRIVATE_KEY": WebPushKey.generate().private_key_base64url,
}
_UNSET = (
    "POSTGRES_DB_URL",
    "WEBAPI_EMAIL_SENDER",
    "RESEND_API_KEY",
    "RESEND_FROM_EMAIL",
    "GOOGLE_MAPS_API_KEY",
    "STRIPE_PORTAL_LOGIN_URL",
    "STRIPE_MANAGED_PAYMENTS",
    "WEBAPI_IMAGE_STORE",
)


@pytest.fixture()
def env(monkeypatch: pytest.MonkeyPatch) -> list[Path]:
    """An environment with every setting, and the config files it was loaded after."""
    loaded: list[Path] = []
    monkeypatch.setattr(config, "load_config_project_env", loaded.append)
    for name, value in _ENV.items():
        monkeypatch.setenv(name, value)
    for name in _UNSET:
        monkeypatch.delenv(name, raising=False)
    return loaded


def test_the_properties_come_from_the_environment(env: list[Path]) -> None:
    """After the service's Config.project, the nearest one up from its code."""
    properties = build_web_api_properties(make_global_properties())

    assert env == [Path("src/webapi/srv/Config.project")]
    assert (properties.host, properties.port) == ("0.0.0.0", 8010)  # nosec B104
    assert properties.storage_engine == JupiterWebApiStorageEngine.SQLITE
    assert properties.sqlite_db_url == "sqlite+aiosqlite:///jupiter.sqlite"
    assert properties.sync_sqlite_db_url == "sqlite+pysqlite:///jupiter.sqlite"
    assert properties.postgres_db_url == ""
    assert properties.alembic_ini_path == Path("/abs/alembic.ini")
    assert properties.apple_native_client_id == "com.example.thrive"
    assert properties.stripe_portal_login_url is None
    assert properties.stripe_managed_payments is False
    assert properties.notification_sender.web_push_private_key != ""


def test_sending_notifications_needs_its_key(
    env: list[Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("WEB_PUSH_PRIVATE_KEY", "")

    with pytest.raises(Exception, match="WEB_PUSH_PRIVATE_KEY is required"):
        build_web_api_properties(make_global_properties())


def test_a_postgres_database_and_the_optional_settings_are_read_when_set(
    env: list[Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("POSTGRES_DB_URL", "postgresql://db.test/thrive")
    monkeypatch.setenv("STRIPE_PORTAL_LOGIN_URL", " https://billing.test/login ")
    monkeypatch.setenv("STRIPE_MANAGED_PAYMENTS", "true")

    properties = build_web_api_properties(make_global_properties())

    assert properties.postgres_db_url == "postgresql+asyncpg://db.test/thrive"
    assert str(properties.stripe_portal_login_url) == "https://billing.test/login"
    assert properties.stripe_managed_payments is True


def test_relative_migration_paths_are_found_up_from_the_code(
    env: list[Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ALEMBIC_INI_PATH", "Config.project")
    monkeypatch.setenv("ALEMBIC_MIGRATIONS_PATH", "Config.project")

    properties = build_web_api_properties(make_global_properties())

    assert properties.alembic_ini_path == Path("src/webapi/srv/Config.project")
    assert properties.alembic_migrations_path == Path("src/webapi/srv/Config.project")


def test_managed_payments_is_true_or_false(
    env: list[Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("STRIPE_MANAGED_PAYMENTS", "yes")

    with pytest.raises(Exception, match="Invalid STRIPE_MANAGED_PAYMENTS 'yes'"):
        build_web_api_properties(make_global_properties())


@pytest.mark.parametrize(
    ("missing", "set_too"),
    [("STRIPE_API_KEY", None), ("STRIPE_WEBHOOK_SECRET", "STRIPE_API_KEY")],
)
def test_selling_through_stripe_needs_its_keys(
    env: list[Path],
    monkeypatch: pytest.MonkeyPatch,
    missing: str,
    set_too: str | None,
) -> None:
    if set_too is not None:
        monkeypatch.setenv(set_too, "sk_test")

    with pytest.raises(Exception, match=f"{missing} is required when COMMERCE=stripe"):
        build_web_api_properties(
            make_global_properties(commerce_backend=JupiterCommerceBackend.STRIPE)
        )


def test_selling_through_stripe_with_its_keys_starts(
    env: list[Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("STRIPE_API_KEY", "sk_test")
    monkeypatch.setenv("STRIPE_WEBHOOK_SECRET", "whsec_test")

    properties = build_web_api_properties(
        make_global_properties(commerce_backend=JupiterCommerceBackend.STRIPE)
    )

    assert properties.stripe_api_key == "sk_test"  # nosec B105


def test_resolving_locations_with_google_maps_needs_its_key(
    env: list[Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    global_properties = make_global_properties(
        location_resolver=JupiterLocationResolver.GOOGLE_MAPS
    )
    with pytest.raises(Exception, match="GOOGLE_MAPS_API_KEY is required"):
        build_web_api_properties(global_properties)

    monkeypatch.setenv("GOOGLE_MAPS_API_KEY", "a-key")
    assert build_web_api_properties(global_properties).google_maps_api_key == "a-key"


def _request(headers: dict[str, str]) -> Request:
    return Request(
        {
            "type": "http",
            "method": "POST",
            "path": "/",
            "headers": [(k.lower().encode(), v.encode()) for k, v in headers.items()],
        }
    )


_A_TRACE_ID = "0b6f4a3e-2c1d-4e5f-8a7b-9c0d1e2f3a4b"


def test_a_guest_session_has_what_the_request_says() -> None:
    """The caller's token, its trace and which app it is."""
    session = _guest_session(
        _request(
            {
                "Authorization": "Bearer a.b.c",
                TRACE_ID_HEADER: _A_TRACE_ID,
                FRONTDOOR_HEADER: "2.0.1:mobile-capacitor:mobile-ios:app-store",
            }
        )
    )

    assert session.auth_token_ext == AuthTokenExt("a.b.c")
    assert session.trace_id.the_trace_id == _A_TRACE_ID
    assert session.component_properties == JupiterComponentProperties.for_app(
        core=AppCore.WEBUI,
        the_shell=AppShell.MOBILE_CAPACITOR,
        platform=AppPlatform.MOBILE_IOS,
        distribution=AppDistribution.APP_STORE,
        version=AppVersion("2.0.1"),
    )


@pytest.mark.parametrize("authorization", [None, "Basic dXNlcjpwYXNz"])
def test_a_guest_session_with_no_bearer_token_has_none(
    authorization: str | None,
) -> None:
    headers = {} if authorization is None else {"Authorization": authorization}

    assert _guest_session(_request(headers)).auth_token_ext is None


@pytest.mark.parametrize("frontdoor", [None, "not:four"])
def test_a_request_from_no_known_app_is_from_the_browser(
    frontdoor: str | None,
) -> None:
    """At the oldest version, with a trace of its own."""
    headers = {} if frontdoor is None else {FRONTDOOR_HEADER: frontdoor}

    session = _guest_session(_request(headers))

    assert session.component_properties == JupiterComponentProperties.for_app(
        core=AppCore.WEBUI,
        the_shell=AppShell.BROWSER,
        platform=AppPlatform.DESKTOP_MACOS,
        distribution=AppDistribution.WEB,
        version=AppVersion("0.0.1"),
    )
    assert session.trace_id.the_trace_id != ""


@pytest.mark.parametrize(
    ("shell", "core"), [(AppShell.API, AppCore.API), (AppShell.CLI, AppCore.CLI)]
)
def test_the_api_and_the_cli_are_their_own_cores(
    shell: AppShell, core: AppCore
) -> None:
    session = _guest_session(
        _request({FRONTDOOR_HEADER: f"1.0.0:{shell.value}:desktop-macos:web"})
    )

    assert session.component_properties == JupiterComponentProperties.for_app(
        core=core,
        the_shell=shell,
        platform=AppPlatform.DESKTOP_MACOS,
        distribution=AppDistribution.WEB,
        version=AppVersion("1.0.0"),
    )


def test_a_signed_in_session_has_the_callers_token() -> None:
    session = _logged_in_session(_request({"Authorization": "Bearer a.b.c"}))

    assert session.auth_token_ext == AuthTokenExt("a.b.c")


def test_a_signed_in_request_with_no_token_is_unauthorized() -> None:
    with pytest.raises(HTTPException) as raised:
        _logged_in_session(_request({}))

    assert raised.value.status_code == 401
    assert raised.value.headers == {"WWW-Authenticate": "Bearer"}


class _SomeHandler(JupiterExceptionHandler[ValueError]):
    @staticmethod
    def get_status_code() -> int:
        return 418

    def get_detail(self, exception: ValueError) -> object:  # type: ignore[override]
        return str(exception)


@pytest.mark.parametrize(
    ("env", "logged"), [(Env.LOCAL, True), (Env.PRODUCTION, False)]
)
def test_a_handled_error_is_logged_only_in_development(
    caplog: pytest.LogCaptureFixture, env: Env, logged: bool
) -> None:
    handler = _SomeHandler(
        make_global_properties(env=env), object(), ValueError  # type: ignore[arg-type]
    )

    with caplog.at_level(logging.ERROR, logger=config.LOGGER.name):
        handler.on_exception(ValueError("bad"))

    assert ("WebAPI exception ValueError: bad" in caplog.text) is logged


def _app_form(world: World | None = None) -> SimpleNamespace:
    """What the app form's own properties and login read from it."""
    global_properties = (
        world.global_properties if world is not None else make_global_properties()
    )
    service_properties = SimpleNamespace(host="0.0.0.0", port=8010)  # nosec B104
    app = SimpleNamespace(
        _global_properties=global_properties, _service_properties=service_properties
    )
    if world is not None:
        app._request_time_provider = world.time
        app._realm_codec_registry = realm_codec_registry()
        app._concept_registry = concept_registry()
        app._auth_token_stamper = world._auth_token_stamper
        app._invocation_recorder = world.invocation_recorder
        app._ports = world.ports
    app.api_version = JupiterWebApiAppForm.api_version.fget(app)  # type: ignore[attr-defined]
    return app


def test_the_app_form_describes_itself_from_the_config() -> None:
    app = _app_form()
    global_properties = make_global_properties()

    def _get(name: str) -> object:
        return getattr(JupiterWebApiAppForm, name).fget(app)

    assert _get("api_description") == global_properties.description
    assert _get("api_version") == str(global_properties.version)
    assert (_get("host"), _get("port")) == ("0.0.0.0", 8010)  # nosec B104
    assert _get("is_live") is False
    assert [
        _get(route)
        for route in (
            "healthz_route",
            "simple_login_route",
            "openapi_json_route",
            "openapi_docs_route",
            "openapi_redoc_route",
        )
    ] == ["/healthz", "/simple-login", "/openapi.json", "/docs", "/redoc"]


def test_every_answer_says_which_instance_gave_it() -> None:
    response = Response()

    JupiterWebApiAppForm.add_headers_to_response(_app_form(), response)  # type: ignore[arg-type]

    assert {
        name: response.headers[name]
        for name in (
            UNIVERSE_HEADER,
            ENV_HEADER,
            INSTANCE_HEADER,
            HOSTING_HEADER,
            VERSION_HEADER,
        )
    } == {
        UNIVERSE_HEADER: "dev",
        ENV_HEADER: "local",
        INSTANCE_HEADER: "unit-tests",
        HOSTING_HEADER: "local",
        VERSION_HEADER: "1.3.3",
    }


async def test_the_simple_login_gives_a_bearer_token_for_the_user(
    world: World,
) -> None:
    """Which the OpenAPI docs' "Authorize" button signs in with."""
    ada = await world.user()

    answer = await JupiterWebApiAppForm.simple_login(
        _app_form(world),  # type: ignore[arg-type]
        str(ada.email_address),
        DEFAULT_PASSWORD,
    )

    assert answer["token_type"] == "bearer"  # nosec B105
    token = AuthTokenExt(answer["access_token"])
    assert world.verify_auth_token(token).user_ref_id == ada.ref_id


@pytest.mark.parametrize(
    ("command_type", "session_type"),
    [
        (JupiterGuestMutationCommand, JupiterGuestSession),
        (JupiterGuestReadonlyCommand, JupiterGuestSession),
        (JupiterLoggedInMutationCommand, JupiterLoggedInSession),
        (JupiterLoggedInReadonlyCommand, JupiterLoggedInSession),
    ],
)
def test_each_kind_of_command_builds_the_session_of_its_kind(
    command_type: type, session_type: type
) -> None:
    """A guest one or a signed in one, from the request."""
    session = command_type._build_session(  # type: ignore[attr-defined]
        None, _request({"Authorization": "Bearer a.b.c"})
    )

    assert isinstance(session, session_type)
    assert cast(
        JupiterGuestSession | JupiterLoggedInSession, session
    ).auth_token_ext == AuthTokenExt("a.b.c")
