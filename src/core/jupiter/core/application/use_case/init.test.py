"""Tests for setting up a user and their workspace in one go, as the CLI does."""

import pytest
from jupiter.core.admin.domain import AdminDomain
from jupiter.core.application.use_case.init import InitArgs, InitResult, InitUseCase
from jupiter.core.apps.big_plans.collection import BigPlanCollection
from jupiter.core.apps.chores.collection import ChoreCollection
from jupiter.core.apps.docs.root import DocCollection
from jupiter.core.apps.habits.collection import HabitCollection
from jupiter.core.apps.initiatives.collection import InitiativeCollection
from jupiter.core.apps.journals.collection import JournalCollection
from jupiter.core.apps.life_plan.root import LifePlan
from jupiter.core.apps.life_plan.sub.aspects.name import AspectName
from jupiter.core.apps.metrics.collection import MetricCollection
from jupiter.core.apps.prm.root import PRM
from jupiter.core.apps.prm.sub.circle.root import Circle
from jupiter.core.apps.schedule.domain import ScheduleDomain
from jupiter.core.apps.schedule.sub.stream.name import ScheduleStreamName
from jupiter.core.apps.schedule.sub.stream.root import ScheduleStream
from jupiter.core.apps.smart_lists.collection import SmartListCollection
from jupiter.core.apps.time_plans.domain import TimePlanDomain
from jupiter.core.apps.todo.domain import TodoDomain
from jupiter.core.apps.vacations.collection import VacationCollection
from jupiter.core.apps.working_mem.collection import WorkingMemCollection
from jupiter.core.auth.sub.local.password_new_plain import PasswordNewPlain
from jupiter.core.auth.sub.local.root import AuthLocal
from jupiter.core.auth.sub.local.sub.recovery_token.root import RecoveryToken
from jupiter.core.common.birth_year import BirthYear
from jupiter.core.common.birthday import Birthday
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.contacts.root import ContactDomain
from jupiter.core.common.sub.inbox_tasks.collection import InboxTaskCollection
from jupiter.core.common.sub.locations.root import LocationDomain
from jupiter.core.common.sub.notes.collection import NoteCollection
from jupiter.core.common.sub.publish.root import PublishDomain
from jupiter.core.common.sub.search.domain import SearchDomain
from jupiter.core.common.sub.tags.root import TagDomain
from jupiter.core.common.sub.time_events.domain import TimeEventDomain
from jupiter.core.common.timezone import Timezone
from jupiter.core.features import UserFeature, WorkspaceFeature
from jupiter.core.gamification.score_log import ScoreLog
from jupiter.core.gc.log import GCLog
from jupiter.core.gen.log import GenLog
from jupiter.core.home.config import HomeConfig
from jupiter.core.hosting import Hosting
from jupiter.core.machine_access.domain import MachineAccessDomain
from jupiter.core.notifications.notification_settings import NotificationSettings
from jupiter.core.push_integrations.group import PushIntegrationGroup
from jupiter.core.stats.log import StatsLog
from jupiter.core.testing.world import AS_GUEST, DEFAULT_PASSWORD, World
from jupiter.core.user_workspace_link.user_workspace_link import (
    UserWorkspaceLinkRepository,
)
from jupiter.core.users.name import UserName
from jupiter.core.users.sub.web_ui_settings.root import WebUiSettings
from jupiter.core.workspaces.name import WorkspaceName
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.entity import StubEntity, TrunkEntity
from jupiter.framework.errors import InputValidationError

_OF_A_USER: list[type[TrunkEntity] | type[StubEntity]] = [
    AuthLocal,
    ScoreLog,
    AdminDomain,
    MachineAccessDomain,
    WebUiSettings,
    NotificationSettings,
]
_OF_A_WORKSPACE: list[type[TrunkEntity] | type[StubEntity]] = [
    HomeConfig,
    VacationCollection,
    LifePlan,
    InboxTaskCollection,
    NoteCollection,
    WorkingMemCollection,
    TimePlanDomain,
    TodoDomain,
    ScheduleDomain,
    HabitCollection,
    ChoreCollection,
    BigPlanCollection,
    InitiativeCollection,
    JournalCollection,
    DocCollection,
    SmartListCollection,
    MetricCollection,
    PRM,
    PushIntegrationGroup,
    TimeEventDomain,
    TagDomain,
    ContactDomain,
    LocationDomain,
    GCLog,
    GenLog,
    StatsLog,
    SearchDomain,
    PublishDomain,
]


def _args(email: str = "bob@example.com", repeat: str = DEFAULT_PASSWORD) -> InitArgs:
    return InitArgs(
        user_email_address=EmailAddress(email),
        user_name=UserName("Bob"),
        user_timezone=Timezone("Europe/Paris"),
        user_feature_flags={UserFeature.GAMIFICATION},
        auth_password=PasswordNewPlain.from_raw(DEFAULT_PASSWORD),
        auth_password_repeat=PasswordNewPlain.from_raw(repeat),
        user_birthday=Birthday(day=3, month=4),
        user_birth_year=BirthYear(1985),
        workspace_name=WorkspaceName("Home"),
        workspace_first_schedule_stream_name=ScheduleStreamName("Family"),
        workspace_root_aspect_name=AspectName("Everything"),
        workspace_feature_flags={WorkspaceFeature.HABITS},
    )


async def _init(world: World) -> InitResult:
    return await world.execute(InitUseCase, _args(), as_user=AS_GUEST)


async def _what_is_made(
    world: World, user_ref_id: EntityId, workspace_ref_id: EntityId
) -> dict[str, int]:
    made: dict[str, int] = {}
    async with world.uow() as uow:
        for kind in _OF_A_USER:
            made[kind.__name__] = (
                1 if await uow.get_for(kind).load_by_parent(user_ref_id) else 0
            )
        for kind in _OF_A_WORKSPACE:
            made[kind.__name__] = (
                1 if await uow.get_for(kind).load_by_parent(workspace_ref_id) else 0
            )
        prm = await uow.get_for(PRM).load_by_parent(workspace_ref_id)
        made["Circle"] = len(await uow.get_for(Circle).find_all(prm.ref_id))
        schedule = await uow.get_for(ScheduleDomain).load_by_parent(workspace_ref_id)
        made["ScheduleStream"] = len(
            await uow.get_for(ScheduleStream).find_all(schedule.ref_id)
        )
    return made


async def test_makes_a_user_their_workspace_and_signs_them_in(world: World) -> None:
    """With what was asked for, and a recovery token to show them once."""
    result = await _init(world)

    user, workspace = result.new_user, result.new_workspace
    assert user.email_address == EmailAddress("bob@example.com")
    assert user.timezone == Timezone("Europe/Paris")
    assert user.is_feature_available(UserFeature.GAMIFICATION)
    assert workspace.name == WorkspaceName("Home")
    assert workspace.is_feature_available(WorkspaceFeature.HABITS)
    assert world.verify_auth_token(result.auth_token_ext).user_ref_id == user.ref_id
    async with world.uow() as uow:
        link = await uow.get(UserWorkspaceLinkRepository).load_by_user(user.ref_id)
        auth = await uow.get_for(AuthLocal).load_by_parent(user.ref_id)
        token = await uow.get_for(RecoveryToken).load_by_parent(auth.ref_id)
        life_plan = await uow.get_for(LifePlan).load_by_parent(workspace.ref_id)
    assert link.workspace_ref_id == workspace.ref_id
    assert token.check_recovery_token(result.recovery_token)
    assert life_plan.birthday == Birthday(day=3, month=4)


async def test_makes_what_signing_up_on_the_web_makes(world: World) -> None:
    """The two ways to start must not drift apart."""
    result = await _init(world)

    by_init = await _what_is_made(
        world, result.new_user.ref_id, result.new_workspace.ref_id
    )
    by_the_web = await _what_is_made(world, world.user_ref_id, world.workspace_ref_id)

    assert by_init == by_the_web
    assert by_init["Circle"] == 7
    assert by_init["ScheduleStream"] == 1


async def test_the_passwords_have_to_match(world: World) -> None:
    """Nothing is made."""
    with pytest.raises(InputValidationError):
        await world.execute(
            InitUseCase, _args(repeat="a-Different-password-2"), as_user=AS_GUEST
        )


def test_is_not_offered_on_a_self_hosted_instance() -> None:
    """There the first user signs up, and then the invited ones."""
    assert InitUseCase.get_excluded_globally() == [Hosting.SELF_HOSTED]
