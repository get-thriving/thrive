"""A Thrive instance for a unit test: a real database, and fakes for the rest.

A `World` is what a use case or a service runs against in a unit test. Its
storage is the real SQLite storage, or the real Postgres storage when the tests
run with `--storage postgres`, on a copy of a database that was migrated and
given one user with one workspace once per test session. What would talk to the
outside (email, the CRM, Stripe, images, locations) is a no-op or a recording
fake. Time stands still until the test moves it (`world.time`); the log of the
mutations that ran nudges its timestamps apart so a use case can run twice.

    async def test_creating_a_chore(world: World) -> None:
        result = await world.execute(ChoreCreateUseCase, ChoreCreateArgs(...))
        async with world.uow() as uow:
            chore = await uow.get_for(Chore).load_by_id(result.new_chore.ref_id)
        assert chore.name == ChoreName("Water the plants")

See ADR 0027.
"""

import functools
import shutil
from collections.abc import AsyncIterator, Callable
from contextlib import AbstractAsyncContextManager, asynccontextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final, TypeVar, cast

import jupiter.core
from jupiter.core.application.use_case.init_create_user_local import (
    InitCreateUserLocalArgs,
    InitCreateUserLocalUseCase,
)
from jupiter.core.application.use_case.init_create_workspace import (
    InitCreateWorkspaceArgs,
    InitCreateWorkspaceUseCase,
)
from jupiter.core.apps.crm.crm import CrmDeploymentContext
from jupiter.core.apps.crm.impl.postgres.indexing_storage_engine import (
    PostgresCRMIndexingStorageEngine,
)
from jupiter.core.apps.crm.impl.sqlite.indexing_storage_engine import (
    SqliteCRMIndexingStorageEngine,
)
from jupiter.core.apps.life_plan.sub.aspects.name import AspectName
from jupiter.core.apps.schedule.sub.stream.name import ScheduleStreamName
from jupiter.core.auth.sub.apple.oauth_client import AppleOauthClient
from jupiter.core.auth.sub.email_verification.use_case.verify import (
    VerifyEmailVerificationAttemptArgs,
    VerifyEmailVerificationAttemptUseCase,
)
from jupiter.core.auth.sub.google.oauth_client import GoogleOauthClient
from jupiter.core.auth.sub.local.password_new_plain import PasswordNewPlain
from jupiter.core.commerce.impl.noop_stripe_client import NoopStripeClient
from jupiter.core.commerce.stripe_client import StripeClient
from jupiter.core.common.birth_year import BirthYear
from jupiter.core.common.birthday import Birthday
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.images.impl.local import LocalImageStore
from jupiter.core.common.sub.locations.resolver.impl.noop import NoOpLocationResolver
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
from jupiter.core.common.timezone import Timezone
from jupiter.core.config import (
    JupiterGlobalProperties,
    JupiterGuestSession,
    JupiterLoggedInSession,
    JupiterPorts,
)
from jupiter.core.features import FeatureControl, WorkspaceFeature
from jupiter.core.notifications.testing.recording_notification_sender import (
    RecordingNotificationSender,
)
from jupiter.core.test_helper.use_case.workspace_set_feature import (
    WorkspaceSetFeatureArgs,
    WorkspaceSetFeatureUseCase,
)
from jupiter.core.testing.component_properties import make_component_properties
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.testing.global_properties import make_global_properties
from jupiter.core.testing.recording_crm import RecordingCRM
from jupiter.core.testing.recording_email_sender import RecordingEmailSender
from jupiter.core.users.name import UserName
from jupiter.core.users.root import User
from jupiter.core.utils.feature_flag_controls import infer_feature_flag_controls
from jupiter.core.workspaces.name import WorkspaceName
from jupiter.core.workspaces.root import Workspace
from jupiter.framework.auth.auth_token import AuthToken
from jupiter.framework.auth.auth_token_ext import AuthTokenExt
from jupiter.framework.auth.auth_token_stamper import AuthTokenStamper
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.trace_id import TraceId
from jupiter.framework.concepts.standard import ModuleExplorerConceptRegistry
from jupiter.framework.context import DomainContext
from jupiter.framework.mutation_inovcation.recorder import MutationInvocationRecorder
from jupiter.framework.mutation_inovcation.recorders.impl.postgres import (
    PostgresMutationInvocationStorageEngine,
)
from jupiter.framework.mutation_inovcation.recorders.impl.sqlite import (
    SqliteMutationInvocationStorageEngine,
)
from jupiter.framework.mutation_inovcation.recorders.persistent import (
    PersistentMutationInvocationRecorder,
)
from jupiter.framework.progress_reporter.reporters.noop import (
    NoOpProgressReporterFactory,
)
from jupiter.framework.realm.standard import ModuleExplorerRealmCodecRegistry
from jupiter.framework.storage.postgres.connection import PostgresConnection
from jupiter.framework.storage.postgres.storage_engine import (
    PostgresDomainStorageEngine,
)
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.storage.sqlite.connection import SqliteConnection
from jupiter.framework.storage.sqlite.storage_engine import SqliteDomainStorageEngine
from jupiter.framework.testing.fixed_time_provider import FixedTimeProvider
from jupiter.framework.testing.postgres_server import PostgresServer
from jupiter.framework.testing.storage_backend import Backend
from jupiter.framework.testing.uniquely_stamped_invocation_recorder import (
    UniquelyStampedMutationInvocationRecorder,
)
from jupiter.framework.time_provider import TimeProvider
from jupiter.framework.use_case import (
    BackgroundMutationUseCase,
    EmptySession,
    GuestMutationUseCase,
    GuestReadonlyUseCase,
    LoggedInMutationUseCase,
    LoggedInReadonlyUseCase,
    UseCase,
)
from jupiter.framework.use_case_io import UseCaseArgsBase, UseCaseResultBase

_UseCaseT = TypeVar("_UseCaseT", bound=UseCase[Any, Any, Any, Any, Any, Any, Any])
_ArgsT = TypeVar("_ArgsT", bound=UseCaseArgsBase)
_ResultT = TypeVar("_ResultT", bound=UseCaseResultBase | None)

_REPO_ROOT: Final[Path] = Path(__file__).resolve().parents[5]
ALEMBIC_INI_PATH: Final[Path] = _REPO_ROOT / "src/core/migrations/alembic.sqlite.ini"
ALEMBIC_MIGRATIONS_PATH: Final[Path] = _REPO_ROOT / "src/core/migrations/sqlite"
POSTGRES_ALEMBIC_INI_PATH: Final[Path] = (
    _REPO_ROOT / "src/core/migrations/alembic.postgres.ini"
)
POSTGRES_ALEMBIC_MIGRATIONS_PATH: Final[Path] = (
    _REPO_ROOT / "src/core/migrations/postgres"
)

_AUTH_TOKEN_SECRET: Final[str] = (  # nosec B105 - only signs test tokens
    "the-unit-tests-sign-their-tokens-with-this"
)

DEFAULT_EMAIL_ADDRESS: Final[str] = "ada@example.com"
DEFAULT_PASSWORD: Final[str] = "a-Strong-password-1"  # nosec B105 - a test user's


class AsGuest:
    """Run a use case as nobody: no one is logged in."""


AS_GUEST: Final[AsGuest] = AsGuest()


@functools.cache
def realm_codec_registry() -> ModuleExplorerRealmCodecRegistry:
    """The codecs of every value and entity of Thrive, built once per test run."""
    return ModuleExplorerRealmCodecRegistry.build_from_module_root(jupiter.core)


@functools.cache
def concept_registry() -> ModuleExplorerConceptRegistry:
    """The concepts of Thrive, built once per test run."""
    return ModuleExplorerConceptRegistry.build_from_module_root(jupiter.core)


def _sqlite_url(db_path: Path) -> str:
    return f"sqlite+aiosqlite:///{db_path}"


@dataclass(frozen=True)
class WorldDatabase:
    """Where a world keeps its data: a SQLite file, or a Postgres database."""

    backend: Backend
    url: str

    @staticmethod
    def sqlite(db_path: Path) -> "WorldDatabase":
        """A SQLite database in a file."""
        return WorldDatabase("sqlite", _sqlite_url(db_path))

    def connection(self) -> SqliteConnection | PostgresConnection:
        """A connection to it, with the migrations of its backend."""
        if self.backend == "sqlite":
            return SqliteConnection(
                SqliteConnection.Config(
                    self.url, ALEMBIC_INI_PATH, ALEMBIC_MIGRATIONS_PATH
                )
            )
        return PostgresConnection(
            PostgresConnection.Config(
                self.url, POSTGRES_ALEMBIC_INI_PATH, POSTGRES_ALEMBIC_MIGRATIONS_PATH
            )
        )


async def _migrate(database: WorldDatabase) -> None:
    connection = database.connection()
    try:
        await connection.prepare()
    finally:
        await connection.dispose()


@dataclass(frozen=True)
class WorldSeed:
    """Migrated databases to start each test from.

    The seed has one user, who has one workspace. The bare one is only migrated,
    for tests of signing up and of what happens before anyone has. They are built
    once per test session (`build`) and copied for each test (`new_database`),
    which is much faster than migrating a database every time. On SQLite they are
    files; on Postgres, template databases on the test worker's server.
    """

    backend: Backend
    seed: str
    bare: str
    user_ref_id: EntityId
    workspace_ref_id: EntityId
    email_address: EmailAddress
    postgres_server: PostgresServer | None = None

    @staticmethod
    async def build(
        directory: Path,
        backend: Backend = "sqlite",
        postgres_server: PostgresServer | None = None,
    ) -> "WorldSeed":
        """Migrate a database, and sign one user up in a copy of it."""
        signed_up: list[EntityId] = []

        async def sign_up(database: WorldDatabase) -> None:
            async with World.open(database, image_root=directory / "images") as world:
                signed_up.extend(
                    await world.sign_up(EmailAddress(DEFAULT_EMAIL_ADDRESS))
                )

        if backend == "sqlite":
            bare_db_path = directory / "bare.sqlite"
            await _migrate(WorldDatabase.sqlite(bare_db_path))
            db_path = directory / "seed.sqlite"
            shutil.copyfile(bare_db_path, db_path)
            await sign_up(WorldDatabase.sqlite(db_path))
            bare, seed = str(bare_db_path), str(db_path)
        else:
            if postgres_server is None:
                raise Exception("A world on Postgres needs a Postgres server")

            async def migrate(url: str) -> None:
                await _migrate(WorldDatabase("postgres", url))

            async def sign_up_on(url: str) -> None:
                await sign_up(WorldDatabase("postgres", url))

            bare = await postgres_server.template("thrive_bare", migrate)
            seed = await postgres_server.template(
                "thrive_seed", sign_up_on, based_on=bare
            )

        user_ref_id, workspace_ref_id = signed_up
        return WorldSeed(
            backend=backend,
            seed=seed,
            bare=bare,
            user_ref_id=user_ref_id,
            workspace_ref_id=workspace_ref_id,
            email_address=EmailAddress(DEFAULT_EMAIL_ADDRESS),
            postgres_server=postgres_server,
        )

    async def new_database(
        self, directory: Path, *, bare: bool = False
    ) -> WorldDatabase:
        """A fresh copy of a database, for one test."""
        source = self.bare if bare else self.seed
        if self.postgres_server is None:
            db_path = directory / "world.sqlite"
            shutil.copyfile(source, db_path)
            return WorldDatabase.sqlite(db_path)
        url = await self.postgres_server.database_from(source)
        return WorldDatabase("postgres", url)

    async def release(self, database: WorldDatabase) -> None:
        """Let go of a copy: a Postgres database is dropped, a file stays."""
        if self.postgres_server is not None:
            await self.postgres_server.drop(database.url)


def _storage_ports(
    connection: SqliteConnection | PostgresConnection,
) -> dict[str, Any]:
    """The storage of the ports, on SQLite or on Postgres, as the WebAPI wires it."""
    realms = realm_codec_registry()
    if isinstance(connection, SqliteConnection):
        return {
            "domain_storage_engine": SqliteDomainStorageEngine.build_from_module_root(
                realms, connection, jupiter.core
            ),
            "search_storage_engine": SqliteSearchStorageEngine(realms, connection),
            "search_indexing_storage_engine": SqliteSearchIndexingStorageEngine(
                realms, connection
            ),
            "crm_indexing_storage_engine": SqliteCRMIndexingStorageEngine(
                realms, connection
            ),
        }
    return {
        "domain_storage_engine": PostgresDomainStorageEngine.build_from_module_root(
            realms, connection, jupiter.core
        ),
        "search_storage_engine": PostgresSearchStorageEngine(realms, connection),
        "search_indexing_storage_engine": PostgresSearchIndexingStorageEngine(
            realms, connection
        ),
        "crm_indexing_storage_engine": PostgresCRMIndexingStorageEngine(
            realms, connection
        ),
    }


class World:
    """A Thrive instance for one unit test. See the module docs."""

    time: Final[FixedTimeProvider]
    global_properties: Final[JupiterGlobalProperties]
    ports: Final[JupiterPorts]
    email_sender: Final[RecordingEmailSender]
    crm: Final[RecordingCRM]
    notification_sender: Final[RecordingNotificationSender]
    invocation_recorder: Final[MutationInvocationRecorder]
    _user_ref_id: EntityId | None
    _workspace_ref_id: EntityId | None
    _auth_token_stamper: Final[AuthTokenStamper]

    def __init__(
        self,
        *,
        time: FixedTimeProvider,
        global_properties: JupiterGlobalProperties,
        ports: JupiterPorts,
        email_sender: RecordingEmailSender,
        crm: RecordingCRM,
        notification_sender: RecordingNotificationSender,
        invocation_recorder: MutationInvocationRecorder,
        user_ref_id: EntityId | None,
        workspace_ref_id: EntityId | None,
    ) -> None:
        """Constructor. Use `World.open`, or the `world` fixture."""
        self.time = time
        self.global_properties = global_properties
        self.ports = ports
        self.email_sender = email_sender
        self.crm = crm
        self.notification_sender = notification_sender
        self.invocation_recorder = invocation_recorder
        self._user_ref_id = user_ref_id
        self._workspace_ref_id = workspace_ref_id
        # Tokens are checked against the real clock, not the test's, so they
        # are stamped with it.
        self._auth_token_stamper = AuthTokenStamper(_AUTH_TOKEN_SECRET, TimeProvider())

    @staticmethod
    @asynccontextmanager
    async def open(
        database: WorldDatabase,
        *,
        image_root: Path,
        seed: WorldSeed | None = None,
        time: FixedTimeProvider | None = None,
        global_properties: JupiterGlobalProperties | None = None,
        stripe_client: StripeClient | None = None,
        google_oauth_client: GoogleOauthClient | None = None,
        apple_oauth_client: AppleOauthClient | None = None,
    ) -> AsyncIterator["World"]:
        """A world over an already migrated database."""
        global_properties = global_properties or make_global_properties()
        time = time or FixedTimeProvider()
        connection = database.connection()
        realms = realm_codec_registry()
        email_sender = RecordingEmailSender()
        deployment = CrmDeploymentContext(
            universe=global_properties.universe,
            env=global_properties.env,
            instance=global_properties.instance,
        )
        crm = RecordingCRM(deployment=deployment)
        notification_sender = RecordingNotificationSender()
        ports = JupiterPorts(
            **_storage_ports(connection),
            crm=crm,
            email_sender=email_sender,
            stripe_client=stripe_client or NoopStripeClient(),
            image_store=LocalImageStore(image_root, global_properties.instance),
            location_resolver=NoOpLocationResolver(),
            notification_sender=notification_sender,
            google_oauth_client=google_oauth_client,
            apple_oauth_client=apple_oauth_client,
        )
        invocation_recorder = UniquelyStampedMutationInvocationRecorder(
            PersistentMutationInvocationRecorder(
                storage_engine=(
                    SqliteMutationInvocationStorageEngine(realms, connection)
                    if isinstance(connection, SqliteConnection)
                    else PostgresMutationInvocationStorageEngine(realms, connection)
                ),
            )
        )
        try:
            yield World(
                time=time,
                global_properties=global_properties,
                ports=ports,
                email_sender=email_sender,
                crm=crm,
                notification_sender=notification_sender,
                invocation_recorder=invocation_recorder,
                user_ref_id=seed.user_ref_id if seed else None,
                workspace_ref_id=seed.workspace_ref_id if seed else None,
            )
        finally:
            await connection.dispose()

    @property
    def user_ref_id(self) -> EntityId:
        """The id of the user use cases run as, unless told otherwise."""
        if self._user_ref_id is None:
            raise Exception("This world has no user yet")
        return self._user_ref_id

    @property
    def workspace_ref_id(self) -> EntityId:
        """The id of the workspace of the user."""
        if self._workspace_ref_id is None:
            raise Exception("This world has no workspace yet")
        return self._workspace_ref_id

    def auth_token_ext(self, user_ref_id: EntityId | None = None) -> AuthTokenExt:
        """A token that logs in as a user, the world's own unless given another."""
        return self._auth_token_stamper.stamp_for_general_long(
            user_ref_id or self.user_ref_id
        ).to_ext()

    def verify_auth_token(self, auth_token_ext: AuthTokenExt) -> AuthToken:
        """What a token a use case handed out says, checked as the WebAPI checks it."""
        return self._auth_token_stamper.verify_auth_token_general(auth_token_ext)

    def use_case(self, use_case_type: type[_UseCaseT]) -> _UseCaseT:
        """An instance of a use case, wired the way the WebAPI wires it."""
        common: dict[str, Any] = {
            "ports": self.ports,
            "global_properties": self.global_properties,
            "time_provider": self.time,
            "realm_codec_registry": realm_codec_registry(),
            "concept_registry": concept_registry(),
        }
        if issubclass(use_case_type, BackgroundMutationUseCase):
            return use_case_type(  # type: ignore[call-arg]
                **common,
                invocation_recorder=self.invocation_recorder,
                progress_reporter_factory=NoOpProgressReporterFactory(),
            )
        if issubclass(use_case_type, GuestMutationUseCase | LoggedInMutationUseCase):
            return use_case_type(  # type: ignore[call-arg]
                **common,
                invocation_recorder=self.invocation_recorder,
                progress_reporter_factory=NoOpProgressReporterFactory(),
                auth_token_stamper=self._auth_token_stamper,
            )
        if issubclass(use_case_type, GuestReadonlyUseCase | LoggedInReadonlyUseCase):
            return use_case_type(  # type: ignore[call-arg]
                **common,
                invocation_reader=self.invocation_recorder,
                auth_token_stamper=self._auth_token_stamper,
            )
        raise Exception(f"Unsupported use case type {use_case_type.__name__}")

    async def execute(
        self,
        use_case_type: type[UseCase[Any, Any, Any, Any, Any, _ArgsT, _ResultT]],
        args: _ArgsT,
        *,
        as_user: EntityId | AsGuest | None = None,
    ) -> _ResultT:
        """Run a use case, as the world's user unless told otherwise.

        Pass `as_user=AS_GUEST` to run it with no one logged in, or the id of
        another user (from `sign_up`) to run it as them. A guest use case runs
        with the user's token unless it is run as a guest.
        """
        use_case = self.use_case(use_case_type)
        trace_id = TraceId.new()
        session: Any
        if issubclass(use_case_type, BackgroundMutationUseCase):
            session = EmptySession()
        elif issubclass(use_case_type, GuestMutationUseCase | GuestReadonlyUseCase):
            token = None
            if not isinstance(as_user, AsGuest) and (
                as_user is not None or self._user_ref_id is not None
            ):
                token = self.auth_token_ext(as_user)
            session = JupiterGuestSession(
                component_properties=make_component_properties(),
                trace_id=trace_id,
                auth_token_ext=token,
            )
        else:
            if isinstance(as_user, AsGuest):
                raise Exception(f"{use_case_type.__name__} needs a logged in user")
            session = JupiterLoggedInSession(
                component_properties=make_component_properties(),
                trace_id=trace_id,
                auth_token_ext=self.auth_token_ext(as_user),
            )
        _, result = await use_case.execute(session, args)
        return cast(_ResultT, result)

    @asynccontextmanager
    async def uow(self) -> AsyncIterator[DomainUnitOfWork]:
        """A unit of work on the world's storage, to set things up or check them."""
        async with self.ports.domain_storage_engine.get_unit_of_work() as uow:
            yield uow

    def domain_context(self) -> DomainContext:
        """A context to build entities with directly, at the world's time."""
        return make_domain_context(
            self.time.get_current_time(),
            f"user:{self.user_ref_id}+workspace:{self.workspace_ref_id}",
        )

    async def user(self) -> User:
        """The world's user, as stored now."""
        async with self.uow() as uow:
            return await uow.get_for(User).load_by_id(self.user_ref_id)

    async def workspace(self) -> Workspace:
        """The world's workspace, as stored now."""
        async with self.uow() as uow:
            return await uow.get_for(Workspace).load_by_id(self.workspace_ref_id)

    async def set_workspace_feature(
        self, feature: WorkspaceFeature, value: bool
    ) -> None:
        """Turn a feature of the world's workspace on or off."""
        await self.execute(
            WorkspaceSetFeatureUseCase, WorkspaceSetFeatureArgs(feature, value)
        )

    async def sign_up_without_a_workspace(
        self,
        email_address: EmailAddress,
        *,
        name: str = "Ada",
        password: str = DEFAULT_PASSWORD,
    ) -> EntityId:
        """Sign a user up, as far as the web app goes before the workspace.

        Where the instance verifies emails, the user has been sent a code and
        has not used it yet. Returns the id of the user.
        """
        user_result = await self.execute(
            InitCreateUserLocalUseCase,
            InitCreateUserLocalArgs(
                user_email_address=email_address,
                user_name=UserName(name),
                auth_password=PasswordNewPlain.from_raw(password),
                auth_password_repeat=PasswordNewPlain.from_raw(password),
            ),
            as_user=AS_GUEST,
        )
        return user_result.new_user.ref_id

    async def sign_up(
        self,
        email_address: EmailAddress,
        *,
        name: str = "Ada",
        password: str = DEFAULT_PASSWORD,
    ) -> tuple[EntityId, EntityId]:
        """Sign a user up and give them a workspace, the way the web app does.

        Where the instance verifies emails, the user enters the code they were
        sent first. The workspace has every feature the instance allows on: a
        test turns off what it is about (`set_workspace_feature`). The first
        user signed up in a world becomes its user. Returns the ids of the user
        and of their workspace.
        """
        user_ref_id = await self.sign_up_without_a_workspace(
            email_address, name=name, password=password
        )
        async with self.uow() as uow:
            verified = (await uow.get_for(User).load_by_id(user_ref_id)).verified
        if not verified:
            (code, *_) = [
                sent.verification_code
                for sent in reversed(self.email_sender.verification_emails)
                if sent.email_address == email_address
            ]
            await self.execute(
                VerifyEmailVerificationAttemptUseCase,
                VerifyEmailVerificationAttemptArgs(code=code),
                as_user=user_ref_id,
            )
        _, workspace_controls = infer_feature_flag_controls(self.global_properties)
        workspace_result = await self.execute(
            InitCreateWorkspaceUseCase,
            InitCreateWorkspaceArgs(
                timezone=Timezone("Europe/London"),
                birthday=Birthday(day=15, month=6),
                birth_year=BirthYear(1990),
                name=WorkspaceName("Work"),
                first_schedule_stream_name=ScheduleStreamName("Work"),
                root_aspect_name=AspectName("Life"),
                feature_flags={
                    feature
                    for feature, control in workspace_controls.controls.items()
                    if control in (FeatureControl.ALWAYS_ON, FeatureControl.USER)
                },
            ),
            as_user=user_ref_id,
        )
        workspace_ref_id = workspace_result.new_workspace.ref_id
        if self._user_ref_id is None:
            self._user_ref_id = user_ref_id
            self._workspace_ref_id = workspace_ref_id
        return user_ref_id, workspace_ref_id


# The type of the `make_world` fixture: it opens a `World` with what `World.open`
# takes, as in `async with make_world(global_properties=...) as world`.
MakeWorld = Callable[..., AbstractAsyncContextManager[World]]
