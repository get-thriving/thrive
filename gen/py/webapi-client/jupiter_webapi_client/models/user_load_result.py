from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.user import User
    from ..models.user_score_history import UserScoreHistory
    from ..models.user_score_overview import UserScoreOverview
    from ..models.user_streak_history import UserStreakHistory
    from ..models.user_streak_overview import UserStreakOverview


T = TypeVar("T", bound="UserLoadResult")


@_attrs_define
class UserLoadResult:
    """User find result.

    Attributes:
        user (User): A user of jupiter.
        user_avatar_url (str): A link an image can be fetched from.

            Absolute (a public bucket), or relative to the origin the page was served
            from (``/images/...``, the WebUI serves those). The relative form keeps the
            local store free of host and port settings: the browser resolves it against
            whatever server the app is talking to.

            The picture generated from a user's name is a link too: an inline SVG.
        user_score_overview (None | Unset | UserScoreOverview):
        user_score_history (None | Unset | UserScoreHistory):
        user_streak_overview (None | Unset | UserStreakOverview):
        user_streak_history (None | Unset | UserStreakHistory):
    """

    user: User
    user_avatar_url: str
    user_score_overview: None | Unset | UserScoreOverview = UNSET
    user_score_history: None | Unset | UserScoreHistory = UNSET
    user_streak_overview: None | Unset | UserStreakOverview = UNSET
    user_streak_history: None | Unset | UserStreakHistory = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.user_score_history import UserScoreHistory  # noqa: PLC0415
        from ..models.user_score_overview import UserScoreOverview  # noqa: PLC0415
        from ..models.user_streak_history import UserStreakHistory  # noqa: PLC0415
        from ..models.user_streak_overview import UserStreakOverview  # noqa: PLC0415

        user = self.user.to_dict()

        user_avatar_url = self.user_avatar_url

        user_score_overview: dict[str, Any] | None | Unset
        if isinstance(self.user_score_overview, Unset):
            user_score_overview = UNSET
        elif isinstance(self.user_score_overview, UserScoreOverview):
            user_score_overview = self.user_score_overview.to_dict()
        else:
            user_score_overview = self.user_score_overview

        user_score_history: dict[str, Any] | None | Unset
        if isinstance(self.user_score_history, Unset):
            user_score_history = UNSET
        elif isinstance(self.user_score_history, UserScoreHistory):
            user_score_history = self.user_score_history.to_dict()
        else:
            user_score_history = self.user_score_history

        user_streak_overview: dict[str, Any] | None | Unset
        if isinstance(self.user_streak_overview, Unset):
            user_streak_overview = UNSET
        elif isinstance(self.user_streak_overview, UserStreakOverview):
            user_streak_overview = self.user_streak_overview.to_dict()
        else:
            user_streak_overview = self.user_streak_overview

        user_streak_history: dict[str, Any] | None | Unset
        if isinstance(self.user_streak_history, Unset):
            user_streak_history = UNSET
        elif isinstance(self.user_streak_history, UserStreakHistory):
            user_streak_history = self.user_streak_history.to_dict()
        else:
            user_streak_history = self.user_streak_history

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "user": user,
                "user_avatar_url": user_avatar_url,
            }
        )
        if user_score_overview is not UNSET:
            field_dict["user_score_overview"] = user_score_overview
        if user_score_history is not UNSET:
            field_dict["user_score_history"] = user_score_history
        if user_streak_overview is not UNSET:
            field_dict["user_streak_overview"] = user_streak_overview
        if user_streak_history is not UNSET:
            field_dict["user_streak_history"] = user_streak_history

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.user import User  # noqa: PLC0415
        from ..models.user_score_history import UserScoreHistory  # noqa: PLC0415
        from ..models.user_score_overview import UserScoreOverview  # noqa: PLC0415
        from ..models.user_streak_history import UserStreakHistory  # noqa: PLC0415
        from ..models.user_streak_overview import UserStreakOverview  # noqa: PLC0415

        d = dict(src_dict)
        user = User.from_dict(d.pop("user"))

        user_avatar_url = d.pop("user_avatar_url")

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

        def _parse_user_score_history(data: object) -> None | Unset | UserScoreHistory:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                user_score_history_type_0 = UserScoreHistory.from_dict(data)

                return user_score_history_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UserScoreHistory, data)

        user_score_history = _parse_user_score_history(d.pop("user_score_history", UNSET))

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

        def _parse_user_streak_history(data: object) -> None | Unset | UserStreakHistory:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                user_streak_history_type_0 = UserStreakHistory.from_dict(data)

                return user_streak_history_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UserStreakHistory, data)

        user_streak_history = _parse_user_streak_history(d.pop("user_streak_history", UNSET))

        user_load_result = cls(
            user=user,
            user_avatar_url=user_avatar_url,
            user_score_overview=user_score_overview,
            user_score_history=user_score_history,
            user_streak_overview=user_streak_overview,
            user_streak_history=user_streak_history,
        )

        user_load_result.additional_properties = d
        return user_load_result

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
