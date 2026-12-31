from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.app_core import AppCore
from ..models.app_distribution import AppDistribution
from ..models.app_distribution_state import AppDistributionState
from ..models.app_platform import AppPlatform
from ..models.app_shell import AppShell
from ..models.env import Env
from ..models.hosting import Hosting
from ..models.user_auth_method import UserAuthMethod
from ..models.user_feature import UserFeature
from ..models.workspace_feature import WorkspaceFeature
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.access import Access
    from ..models.load_top_level_info_result_default_user_feature_flags import (
        LoadTopLevelInfoResultDefaultUserFeatureFlags,
    )
    from ..models.load_top_level_info_result_default_workspace_feature_flags import (
        LoadTopLevelInfoResultDefaultWorkspaceFeatureFlags,
    )
    from ..models.user import User
    from ..models.user_feature_flags_controls import UserFeatureFlagsControls
    from ..models.user_score_overview import UserScoreOverview
    from ..models.user_streak_overview import UserStreakOverview
    from ..models.workspace import Workspace
    from ..models.workspace_feature_flags_controls import WorkspaceFeatureFlagsControls


T = TypeVar("T", bound="LoadTopLevelInfoResult")


@_attrs_define
class LoadTopLevelInfoResult:
    """Load user and workspace result.

    Attributes:
        env (Env): An environment for a jupiter application.
        hosting (Hosting): The type of hosting jupiter is run into.
        needs_first_user (bool):
        user_feature_flag_controls (UserFeatureFlagsControls): Feature settings controls for the user.
        default_user_feature_flags (LoadTopLevelInfoResultDefaultUserFeatureFlags):
        default_workspace_name (str): The workspace name.
        default_first_schedule_stream_name (str): The name of a schedule stream.
        default_root_aspect_name (str): The aspect name.
        workspace_feature_flag_controls (WorkspaceFeatureFlagsControls): Feature settings controls for the workspace.
        default_workspace_feature_flags (LoadTopLevelInfoResultDefaultWorkspaceFeatureFlags):
        workspace_feature_hack (WorkspaceFeature): A particular feature of a jupiter workspace.
        user_linked_auth_methods (list[UserAuthMethod]):
        user (None | Unset | User):
        user_avatar_url (None | str | Unset):
        access (Access | None | Unset):
        user_score_overview (None | Unset | UserScoreOverview):
        user_streak_overview (None | Unset | UserStreakOverview):
        workspace (None | Unset | Workspace):
        user_feature_hack (None | Unset | UserFeature):
        app_core_hack (AppCore | None | Unset):
        app_shell_hack (AppShell | None | Unset):
        app_platform_hack (AppPlatform | None | Unset):
        app_distribution_hack (AppDistribution | None | Unset):
        app_distribution_state_hack (AppDistributionState | None | Unset):
    """

    env: Env
    hosting: Hosting
    needs_first_user: bool
    user_feature_flag_controls: UserFeatureFlagsControls
    default_user_feature_flags: LoadTopLevelInfoResultDefaultUserFeatureFlags
    default_workspace_name: str
    default_first_schedule_stream_name: str
    default_root_aspect_name: str
    workspace_feature_flag_controls: WorkspaceFeatureFlagsControls
    default_workspace_feature_flags: LoadTopLevelInfoResultDefaultWorkspaceFeatureFlags
    workspace_feature_hack: WorkspaceFeature
    user_linked_auth_methods: list[UserAuthMethod]
    user: None | Unset | User = UNSET
    user_avatar_url: None | str | Unset = UNSET
    access: Access | None | Unset = UNSET
    user_score_overview: None | Unset | UserScoreOverview = UNSET
    user_streak_overview: None | Unset | UserStreakOverview = UNSET
    workspace: None | Unset | Workspace = UNSET
    user_feature_hack: None | Unset | UserFeature = UNSET
    app_core_hack: AppCore | None | Unset = UNSET
    app_shell_hack: AppShell | None | Unset = UNSET
    app_platform_hack: AppPlatform | None | Unset = UNSET
    app_distribution_hack: AppDistribution | None | Unset = UNSET
    app_distribution_state_hack: AppDistributionState | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.access import Access  # noqa: PLC0415
        from ..models.user import User  # noqa: PLC0415
        from ..models.user_score_overview import UserScoreOverview  # noqa: PLC0415
        from ..models.user_streak_overview import UserStreakOverview  # noqa: PLC0415
        from ..models.workspace import Workspace  # noqa: PLC0415

        env = self.env.value

        hosting = self.hosting.value

        needs_first_user = self.needs_first_user

        user_feature_flag_controls = self.user_feature_flag_controls.to_dict()

        default_user_feature_flags = self.default_user_feature_flags.to_dict()

        default_workspace_name = self.default_workspace_name

        default_first_schedule_stream_name = self.default_first_schedule_stream_name

        default_root_aspect_name = self.default_root_aspect_name

        workspace_feature_flag_controls = self.workspace_feature_flag_controls.to_dict()

        default_workspace_feature_flags = self.default_workspace_feature_flags.to_dict()

        workspace_feature_hack = self.workspace_feature_hack.value

        user_linked_auth_methods = []
        for user_linked_auth_methods_item_data in self.user_linked_auth_methods:
            user_linked_auth_methods_item = user_linked_auth_methods_item_data.value
            user_linked_auth_methods.append(user_linked_auth_methods_item)

        user: dict[str, Any] | None | Unset
        if isinstance(self.user, Unset):
            user = UNSET
        elif isinstance(self.user, User):
            user = self.user.to_dict()
        else:
            user = self.user

        user_avatar_url: None | str | Unset
        if isinstance(self.user_avatar_url, Unset):
            user_avatar_url = UNSET
        else:
            user_avatar_url = self.user_avatar_url

        access: dict[str, Any] | None | Unset
        if isinstance(self.access, Unset):
            access = UNSET
        elif isinstance(self.access, Access):
            access = self.access.to_dict()
        else:
            access = self.access

        user_score_overview: dict[str, Any] | None | Unset
        if isinstance(self.user_score_overview, Unset):
            user_score_overview = UNSET
        elif isinstance(self.user_score_overview, UserScoreOverview):
            user_score_overview = self.user_score_overview.to_dict()
        else:
            user_score_overview = self.user_score_overview

        user_streak_overview: dict[str, Any] | None | Unset
        if isinstance(self.user_streak_overview, Unset):
            user_streak_overview = UNSET
        elif isinstance(self.user_streak_overview, UserStreakOverview):
            user_streak_overview = self.user_streak_overview.to_dict()
        else:
            user_streak_overview = self.user_streak_overview

        workspace: dict[str, Any] | None | Unset
        if isinstance(self.workspace, Unset):
            workspace = UNSET
        elif isinstance(self.workspace, Workspace):
            workspace = self.workspace.to_dict()
        else:
            workspace = self.workspace

        user_feature_hack: None | str | Unset
        if isinstance(self.user_feature_hack, Unset):
            user_feature_hack = UNSET
        elif isinstance(self.user_feature_hack, UserFeature):
            user_feature_hack = self.user_feature_hack.value
        else:
            user_feature_hack = self.user_feature_hack

        app_core_hack: None | str | Unset
        if isinstance(self.app_core_hack, Unset):
            app_core_hack = UNSET
        elif isinstance(self.app_core_hack, AppCore):
            app_core_hack = self.app_core_hack.value
        else:
            app_core_hack = self.app_core_hack

        app_shell_hack: None | str | Unset
        if isinstance(self.app_shell_hack, Unset):
            app_shell_hack = UNSET
        elif isinstance(self.app_shell_hack, AppShell):
            app_shell_hack = self.app_shell_hack.value
        else:
            app_shell_hack = self.app_shell_hack

        app_platform_hack: None | str | Unset
        if isinstance(self.app_platform_hack, Unset):
            app_platform_hack = UNSET
        elif isinstance(self.app_platform_hack, AppPlatform):
            app_platform_hack = self.app_platform_hack.value
        else:
            app_platform_hack = self.app_platform_hack

        app_distribution_hack: None | str | Unset
        if isinstance(self.app_distribution_hack, Unset):
            app_distribution_hack = UNSET
        elif isinstance(self.app_distribution_hack, AppDistribution):
            app_distribution_hack = self.app_distribution_hack.value
        else:
            app_distribution_hack = self.app_distribution_hack

        app_distribution_state_hack: None | str | Unset
        if isinstance(self.app_distribution_state_hack, Unset):
            app_distribution_state_hack = UNSET
        elif isinstance(self.app_distribution_state_hack, AppDistributionState):
            app_distribution_state_hack = self.app_distribution_state_hack.value
        else:
            app_distribution_state_hack = self.app_distribution_state_hack

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "env": env,
                "hosting": hosting,
                "needs_first_user": needs_first_user,
                "user_feature_flag_controls": user_feature_flag_controls,
                "default_user_feature_flags": default_user_feature_flags,
                "default_workspace_name": default_workspace_name,
                "default_first_schedule_stream_name": default_first_schedule_stream_name,
                "default_root_aspect_name": default_root_aspect_name,
                "workspace_feature_flag_controls": workspace_feature_flag_controls,
                "default_workspace_feature_flags": default_workspace_feature_flags,
                "workspace_feature_hack": workspace_feature_hack,
                "user_linked_auth_methods": user_linked_auth_methods,
            }
        )
        if user is not UNSET:
            field_dict["user"] = user
        if user_avatar_url is not UNSET:
            field_dict["user_avatar_url"] = user_avatar_url
        if access is not UNSET:
            field_dict["access"] = access
        if user_score_overview is not UNSET:
            field_dict["user_score_overview"] = user_score_overview
        if user_streak_overview is not UNSET:
            field_dict["user_streak_overview"] = user_streak_overview
        if workspace is not UNSET:
            field_dict["workspace"] = workspace
        if user_feature_hack is not UNSET:
            field_dict["user_feature_hack"] = user_feature_hack
        if app_core_hack is not UNSET:
            field_dict["app_core_hack"] = app_core_hack
        if app_shell_hack is not UNSET:
            field_dict["app_shell_hack"] = app_shell_hack
        if app_platform_hack is not UNSET:
            field_dict["app_platform_hack"] = app_platform_hack
        if app_distribution_hack is not UNSET:
            field_dict["app_distribution_hack"] = app_distribution_hack
        if app_distribution_state_hack is not UNSET:
            field_dict["app_distribution_state_hack"] = app_distribution_state_hack

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.access import Access  # noqa: PLC0415
        from ..models.load_top_level_info_result_default_user_feature_flags import (
            LoadTopLevelInfoResultDefaultUserFeatureFlags,  # noqa: PLC0415
        )
        from ..models.load_top_level_info_result_default_workspace_feature_flags import (
            LoadTopLevelInfoResultDefaultWorkspaceFeatureFlags,  # noqa: PLC0415
        )
        from ..models.user import User  # noqa: PLC0415
        from ..models.user_feature_flags_controls import UserFeatureFlagsControls  # noqa: PLC0415
        from ..models.user_score_overview import UserScoreOverview  # noqa: PLC0415
        from ..models.user_streak_overview import UserStreakOverview  # noqa: PLC0415
        from ..models.workspace import Workspace  # noqa: PLC0415
        from ..models.workspace_feature_flags_controls import WorkspaceFeatureFlagsControls  # noqa: PLC0415

        d = dict(src_dict)
        env = Env(d.pop("env"))

        hosting = Hosting(d.pop("hosting"))

        needs_first_user = d.pop("needs_first_user")

        user_feature_flag_controls = UserFeatureFlagsControls.from_dict(d.pop("user_feature_flag_controls"))

        default_user_feature_flags = LoadTopLevelInfoResultDefaultUserFeatureFlags.from_dict(
            d.pop("default_user_feature_flags")
        )

        default_workspace_name = d.pop("default_workspace_name")

        default_first_schedule_stream_name = d.pop("default_first_schedule_stream_name")

        default_root_aspect_name = d.pop("default_root_aspect_name")

        workspace_feature_flag_controls = WorkspaceFeatureFlagsControls.from_dict(
            d.pop("workspace_feature_flag_controls")
        )

        default_workspace_feature_flags = LoadTopLevelInfoResultDefaultWorkspaceFeatureFlags.from_dict(
            d.pop("default_workspace_feature_flags")
        )

        workspace_feature_hack = WorkspaceFeature(d.pop("workspace_feature_hack"))

        user_linked_auth_methods = []
        _user_linked_auth_methods = d.pop("user_linked_auth_methods")
        for user_linked_auth_methods_item_data in _user_linked_auth_methods:
            user_linked_auth_methods_item = UserAuthMethod(user_linked_auth_methods_item_data)

            user_linked_auth_methods.append(user_linked_auth_methods_item)

        def _parse_user(data: object) -> None | Unset | User:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                user_type_0 = User.from_dict(data)

                return user_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | User, data)

        user = _parse_user(d.pop("user", UNSET))

        def _parse_user_avatar_url(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        user_avatar_url = _parse_user_avatar_url(d.pop("user_avatar_url", UNSET))

        def _parse_access(data: object) -> Access | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                access_type_0 = Access.from_dict(data)

                return access_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(Access | None | Unset, data)

        access = _parse_access(d.pop("access", UNSET))

        def _parse_user_score_overview(data: object) -> None | Unset | UserScoreOverview:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                user_score_overview_type_0 = UserScoreOverview.from_dict(data)

                return user_score_overview_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UserScoreOverview, data)

        user_score_overview = _parse_user_score_overview(d.pop("user_score_overview", UNSET))

        def _parse_user_streak_overview(data: object) -> None | Unset | UserStreakOverview:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                user_streak_overview_type_0 = UserStreakOverview.from_dict(data)

                return user_streak_overview_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UserStreakOverview, data)

        user_streak_overview = _parse_user_streak_overview(d.pop("user_streak_overview", UNSET))

        def _parse_workspace(data: object) -> None | Unset | Workspace:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                workspace_type_0 = Workspace.from_dict(data)

                return workspace_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | Workspace, data)

        workspace = _parse_workspace(d.pop("workspace", UNSET))

        def _parse_user_feature_hack(data: object) -> None | Unset | UserFeature:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                user_feature_hack_type_0 = UserFeature(data)

                return user_feature_hack_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UserFeature, data)

        user_feature_hack = _parse_user_feature_hack(d.pop("user_feature_hack", UNSET))

        def _parse_app_core_hack(data: object) -> AppCore | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                app_core_hack_type_0 = AppCore(data)

                return app_core_hack_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AppCore | None | Unset, data)

        app_core_hack = _parse_app_core_hack(d.pop("app_core_hack", UNSET))

        def _parse_app_shell_hack(data: object) -> AppShell | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                app_shell_hack_type_0 = AppShell(data)

                return app_shell_hack_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AppShell | None | Unset, data)

        app_shell_hack = _parse_app_shell_hack(d.pop("app_shell_hack", UNSET))

        def _parse_app_platform_hack(data: object) -> AppPlatform | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                app_platform_hack_type_0 = AppPlatform(data)

                return app_platform_hack_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AppPlatform | None | Unset, data)

        app_platform_hack = _parse_app_platform_hack(d.pop("app_platform_hack", UNSET))

        def _parse_app_distribution_hack(data: object) -> AppDistribution | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                app_distribution_hack_type_0 = AppDistribution(data)

                return app_distribution_hack_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AppDistribution | None | Unset, data)

        app_distribution_hack = _parse_app_distribution_hack(d.pop("app_distribution_hack", UNSET))

        def _parse_app_distribution_state_hack(data: object) -> AppDistributionState | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                app_distribution_state_hack_type_0 = AppDistributionState(data)

                return app_distribution_state_hack_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AppDistributionState | None | Unset, data)

        app_distribution_state_hack = _parse_app_distribution_state_hack(d.pop("app_distribution_state_hack", UNSET))

        load_top_level_info_result = cls(
            env=env,
            hosting=hosting,
            needs_first_user=needs_first_user,
            user_feature_flag_controls=user_feature_flag_controls,
            default_user_feature_flags=default_user_feature_flags,
            default_workspace_name=default_workspace_name,
            default_first_schedule_stream_name=default_first_schedule_stream_name,
            default_root_aspect_name=default_root_aspect_name,
            workspace_feature_flag_controls=workspace_feature_flag_controls,
            default_workspace_feature_flags=default_workspace_feature_flags,
            workspace_feature_hack=workspace_feature_hack,
            user_linked_auth_methods=user_linked_auth_methods,
            user=user,
            user_avatar_url=user_avatar_url,
            access=access,
            user_score_overview=user_score_overview,
            user_streak_overview=user_streak_overview,
            workspace=workspace,
            user_feature_hack=user_feature_hack,
            app_core_hack=app_core_hack,
            app_shell_hack=app_shell_hack,
            app_platform_hack=app_platform_hack,
            app_distribution_hack=app_distribution_hack,
            app_distribution_state_hack=app_distribution_state_hack,
        )

        load_top_level_info_result.additional_properties = d
        return load_top_level_info_result

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
