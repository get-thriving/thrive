"""The command for loading workspaces if they exist."""

from jupiter.core.app import (
    AppCore,
    AppDistribution,
    AppDistributionState,
    AppPlatform,
    AppShell,
)
from jupiter.core.apps.habits.collection import HabitCollection
from jupiter.core.apps.habits.sub.habit.root import Habit
from jupiter.core.apps.life_plan.sub.aspects.name import AspectName
from jupiter.core.apps.schedule.sub.stream.name import ScheduleStreamName
from jupiter.core.auth.auth_method import UserAuthMethod
from jupiter.core.auth.service.load_linked_auth_methods import (
    LoadLinkedAuthMethodsService,
)
from jupiter.core.common.sub.images.sub.image.image_url import ImageUrl
from jupiter.core.config import (
    JupiterGuestReadonlyContext,
    JupiterGuestReadonlyUseCase,
)
from jupiter.core.env import Env
from jupiter.core.features import (
    BASIC_USER_FEATURE_FLAGS,
    BASIC_WORKSPACE_FEATURE_FLAGS,
    UserFeature,
    UserFeatureFlags,
    UserFeatureFlagsControls,
    WorkspaceFeature,
    WorkspaceFeatureFlags,
    WorkspaceFeatureFlagsControls,
)
from jupiter.core.gamification.service.score_overview import (
    ScoreOverviewService,
)
from jupiter.core.gamification.user_score_overview import (
    UserScoreOverview,
)
from jupiter.core.hosting import Hosting
from jupiter.core.licensing.access import Access
from jupiter.core.licensing.service.resolve_access import ResolveAccessService
from jupiter.core.user_workspace_link.user_workspace_link import (
    UserWorkspaceLinkNotFoundError,
    UserWorkspaceLinkRepository,
)
from jupiter.core.users.root import User, UserNotFoundError
from jupiter.core.users.service.create_local_user import CreateLocalUserService
from jupiter.core.users.service.load_user_avatar_url import LoadUserAvatarUrlService
from jupiter.core.utils.feature_flag_controls import infer_feature_flag_controls
from jupiter.core.workspaces.name import WorkspaceName
from jupiter.core.workspaces.root import (
    Workspace,
    WorkspaceNotFoundError,
)
from jupiter.framework.use_case_io import (
    UseCaseArgsBase,
    UseCaseResultBase,
    use_case_args,
    use_case_result,
)


@use_case_args
class LoadTopLevelInfoArgs(UseCaseArgsBase):
    """Load user and workspsace args."""


@use_case_result
class LoadTopLevelInfoResult(UseCaseResultBase):
    """Load user and workspace result."""

    env: Env
    hosting: Hosting
    # Whether the instance has no user yet, and so is waiting for its first, who
    # sets it up. Never so for hosted, which anyone can sign up on.
    needs_first_user: bool
    user_feature_flag_controls: UserFeatureFlagsControls
    default_user_feature_flags: UserFeatureFlags
    default_workspace_name: WorkspaceName
    default_first_schedule_stream_name: ScheduleStreamName
    default_root_aspect_name: AspectName
    workspace_feature_flag_controls: WorkspaceFeatureFlagsControls
    default_workspace_feature_flags: WorkspaceFeatureFlags
    workspace_feature_hack: WorkspaceFeature
    user: User | None
    user_avatar_url: ImageUrl | None
    user_linked_auth_methods: list[UserAuthMethod]
    # Where the user stands with their license. None if there is no user.
    access: Access | None
    user_score_overview: UserScoreOverview | None
    workspace: Workspace | None
    user_feature_hack: UserFeature | None
    app_core_hack: AppCore | None
    app_shell_hack: AppShell | None
    app_platform_hack: AppPlatform | None
    app_distribution_hack: AppDistribution | None
    app_distribution_state_hack: AppDistributionState | None
    # How many of the workspace's habits were edited and not synced since, so
    # the top bar can say so (ADR 0029). 0 with no workspace.
    sync_pending_count: int


class LoadTopLevelInfoUseCase(
    JupiterGuestReadonlyUseCase[LoadTopLevelInfoArgs, LoadTopLevelInfoResult],
):
    """The command for loading a user and workspace if they exist and other data too."""

    async def _execute(
        self,
        context: JupiterGuestReadonlyContext,
        args: LoadTopLevelInfoArgs,
    ) -> LoadTopLevelInfoResult:
        """Execute the command's action."""
        (
            user_feature_flags_controls,
            workspace_feature_flags_controls,
        ) = infer_feature_flag_controls(self._global_properties)

        async with self._ports.domain_storage_engine.get_unit_of_work() as uow:
            linked_auth_methods: list[UserAuthMethod] = []
            user_avatar_url: ImageUrl | None = None
            access: Access | None = None
            sync_pending_count = 0
            needs_first_user = await CreateLocalUserService(
                self._ports, self._global_properties, self._time_provider
            ).needs_first_user(uow)
            if context.auth_token is None:
                user = None
                workspace = None
                user_score_overview = None
            else:
                try:
                    user = await uow.get_for(User).load_by_id(
                        context.auth_token.user_ref_id
                    )
                except UserNotFoundError:
                    user = None
                    workspace = None
                    user_score_overview = None
                else:
                    linked_auth_methods = await LoadLinkedAuthMethodsService().do_it(
                        uow, user.ref_id
                    )
                    access = await ResolveAccessService(
                        self._global_properties.hosting
                    ).do_it(uow, user, self._time_provider.get_current_time())
                    user_avatar_url = await LoadUserAvatarUrlService(
                        self._ports.image_store
                    ).do_it(uow, user)
                    workspace = None
                    user_score_overview = None
                    try:
                        user_workspace_link = await uow.get(
                            UserWorkspaceLinkRepository
                        ).load_by_user(context.auth_token.user_ref_id)
                        workspace = await uow.get_for(Workspace).load_by_id(
                            user_workspace_link.workspace_ref_id
                        )
                    except UserWorkspaceLinkNotFoundError:
                        pass
                    except WorkspaceNotFoundError:
                        pass
                    else:
                        if workspace.is_feature_available(WorkspaceFeature.HABITS):
                            habit_collection = await uow.get_for(
                                HabitCollection
                            ).load_by_parent(workspace.ref_id)
                            habits = await uow.get_for(Habit).find_all_generic(
                                parent_ref_id=habit_collection.ref_id,
                                allow_archived=False,
                            )
                            sync_pending_count = sum(
                                1 for habit in habits if habit.is_sync_pending
                            )
                        if user.is_feature_available(UserFeature.GAMIFICATION):
                            user_score_overview = await ScoreOverviewService().do_it(
                                uow,
                                user,
                                self._time_provider.get_current_time(),
                            )

        return LoadTopLevelInfoResult(
            env=self._global_properties.env,
            hosting=self._global_properties.hosting,
            needs_first_user=needs_first_user,
            user_feature_flag_controls=user_feature_flags_controls,
            default_user_feature_flags=BASIC_USER_FEATURE_FLAGS,
            default_workspace_name=WorkspaceName("Work"),
            default_first_schedule_stream_name=ScheduleStreamName("Events"),
            default_root_aspect_name=AspectName("Life"),
            workspace_feature_flag_controls=workspace_feature_flags_controls,
            default_workspace_feature_flags=BASIC_WORKSPACE_FEATURE_FLAGS,
            workspace_feature_hack=WorkspaceFeature.TODO_TASK,
            user=user,
            user_avatar_url=user_avatar_url,
            user_linked_auth_methods=linked_auth_methods,
            access=access,
            user_score_overview=user_score_overview,
            workspace=workspace,
            user_feature_hack=UserFeature.GAMIFICATION,
            app_core_hack=AppCore.WEBUI,
            app_shell_hack=AppShell.BROWSER,
            app_platform_hack=AppPlatform.DESKTOP_MACOS,
            app_distribution_hack=AppDistribution.WEB,
            app_distribution_state_hack=AppDistributionState.READY,
            sync_pending_count=sync_pending_count,
        )
