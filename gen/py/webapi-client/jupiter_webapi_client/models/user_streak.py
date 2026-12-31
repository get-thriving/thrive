from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.streak_run import StreakRun


T = TypeVar("T", bound="UserStreak")


@_attrs_define
class UserStreak:
    """How a user stands with a streak.

    Attributes:
        has_today (bool):
        current_run (None | StreakRun | Unset):
        last_run (None | StreakRun | Unset):
        best_run (None | StreakRun | Unset):
    """

    has_today: bool
    current_run: None | StreakRun | Unset = UNSET
    last_run: None | StreakRun | Unset = UNSET
    best_run: None | StreakRun | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.streak_run import StreakRun  # noqa: PLC0415

        has_today = self.has_today

        current_run: dict[str, Any] | None | Unset
        if isinstance(self.current_run, Unset):
            current_run = UNSET
        elif isinstance(self.current_run, StreakRun):
            current_run = self.current_run.to_dict()
        else:
            current_run = self.current_run

        last_run: dict[str, Any] | None | Unset
        if isinstance(self.last_run, Unset):
            last_run = UNSET
        elif isinstance(self.last_run, StreakRun):
            last_run = self.last_run.to_dict()
        else:
            last_run = self.last_run

        best_run: dict[str, Any] | None | Unset
        if isinstance(self.best_run, Unset):
            best_run = UNSET
        elif isinstance(self.best_run, StreakRun):
            best_run = self.best_run.to_dict()
        else:
            best_run = self.best_run

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "has_today": has_today,
            }
        )
        if current_run is not UNSET:
            field_dict["current_run"] = current_run
        if last_run is not UNSET:
            field_dict["last_run"] = last_run
        if best_run is not UNSET:
            field_dict["best_run"] = best_run

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.streak_run import StreakRun  # noqa: PLC0415

        d = dict(src_dict)
        has_today = d.pop("has_today")

        def _parse_current_run(data: object) -> None | StreakRun | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                current_run_type_0 = StreakRun.from_dict(data)

                return current_run_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | StreakRun | Unset, data)

        current_run = _parse_current_run(d.pop("current_run", UNSET))

        def _parse_last_run(data: object) -> None | StreakRun | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                last_run_type_0 = StreakRun.from_dict(data)

                return last_run_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | StreakRun | Unset, data)

        last_run = _parse_last_run(d.pop("last_run", UNSET))

        def _parse_best_run(data: object) -> None | StreakRun | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                best_run_type_0 = StreakRun.from_dict(data)

                return best_run_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | StreakRun | Unset, data)

        best_run = _parse_best_run(d.pop("best_run", UNSET))

        user_streak = cls(
            has_today=has_today,
            current_run=current_run,
            last_run=last_run,
            best_run=best_run,
        )

        user_streak.additional_properties = d
        return user_streak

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
