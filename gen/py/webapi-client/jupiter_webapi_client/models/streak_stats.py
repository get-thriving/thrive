from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.streak_kind import StreakKind
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.streak_run import StreakRun


T = TypeVar("T", bound="StreakStats")


@_attrs_define
class StreakStats:
    """Statistics about a streak, worked out from the days it is made of.

    Whether the last run still goes on is not kept here, as it changes with the
    days that go by, and not just with what is done.

        Attributes:
            created_time (str): A timestamp in the application.
            last_modified_time (str): A timestamp in the application.
            score_log_ref_id (str):
            kind (StreakKind): What has to be done on a day for it to count in a streak.
            last_run (None | StreakRun | Unset):
            best_run (None | StreakRun | Unset):
    """

    created_time: str
    last_modified_time: str
    score_log_ref_id: str
    kind: StreakKind
    last_run: None | StreakRun | Unset = UNSET
    best_run: None | StreakRun | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.streak_run import StreakRun  # noqa: PLC0415

        created_time = self.created_time

        last_modified_time = self.last_modified_time

        score_log_ref_id = self.score_log_ref_id

        kind = self.kind.value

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
                "created_time": created_time,
                "last_modified_time": last_modified_time,
                "score_log_ref_id": score_log_ref_id,
                "kind": kind,
            }
        )
        if last_run is not UNSET:
            field_dict["last_run"] = last_run
        if best_run is not UNSET:
            field_dict["best_run"] = best_run

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.streak_run import StreakRun  # noqa: PLC0415

        d = dict(src_dict)
        created_time = d.pop("created_time")

        last_modified_time = d.pop("last_modified_time")

        score_log_ref_id = d.pop("score_log_ref_id")

        kind = StreakKind(d.pop("kind"))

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

        streak_stats = cls(
            created_time=created_time,
            last_modified_time=last_modified_time,
            score_log_ref_id=score_log_ref_id,
            kind=kind,
            last_run=last_run,
            best_run=best_run,
        )

        streak_stats.additional_properties = d
        return streak_stats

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
