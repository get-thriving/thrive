from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.initiative_checkpoint_state import InitiativeCheckpointState
from ..types import UNSET, Unset

T = TypeVar("T", bound="InitiativeCheckpointProgress")


@_attrs_define
class InitiativeCheckpointProgress:
    """How one checkpoint went: what was wanted by when, and what there was.

    The day is that of what there was, for a metric. The counts are of the stretch
    that leads to the checkpoint, for a share of the times something is due.

        Attributes:
            value (float):
            date (str): A date or possibly a datetime for the application.
            state (InitiativeCheckpointState): How one checkpoint went.
            actual (float | None | Unset):
            actual_on (None | str | Unset):
            done_cnt (int | None | Unset):
            total_cnt (int | None | Unset):
    """

    value: float
    date: str
    state: InitiativeCheckpointState
    actual: float | None | Unset = UNSET
    actual_on: None | str | Unset = UNSET
    done_cnt: int | None | Unset = UNSET
    total_cnt: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        value = self.value

        date = self.date

        state = self.state.value

        actual: float | None | Unset
        if isinstance(self.actual, Unset):
            actual = UNSET
        else:
            actual = self.actual

        actual_on: None | str | Unset
        if isinstance(self.actual_on, Unset):
            actual_on = UNSET
        else:
            actual_on = self.actual_on

        done_cnt: int | None | Unset
        if isinstance(self.done_cnt, Unset):
            done_cnt = UNSET
        else:
            done_cnt = self.done_cnt

        total_cnt: int | None | Unset
        if isinstance(self.total_cnt, Unset):
            total_cnt = UNSET
        else:
            total_cnt = self.total_cnt

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "value": value,
                "date": date,
                "state": state,
            }
        )
        if actual is not UNSET:
            field_dict["actual"] = actual
        if actual_on is not UNSET:
            field_dict["actual_on"] = actual_on
        if done_cnt is not UNSET:
            field_dict["done_cnt"] = done_cnt
        if total_cnt is not UNSET:
            field_dict["total_cnt"] = total_cnt

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        value = d.pop("value")

        date = d.pop("date")

        state = InitiativeCheckpointState(d.pop("state"))

        def _parse_actual(data: object) -> float | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(float | None | Unset, data)

        actual = _parse_actual(d.pop("actual", UNSET))

        def _parse_actual_on(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        actual_on = _parse_actual_on(d.pop("actual_on", UNSET))

        def _parse_done_cnt(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        done_cnt = _parse_done_cnt(d.pop("done_cnt", UNSET))

        def _parse_total_cnt(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        total_cnt = _parse_total_cnt(d.pop("total_cnt", UNSET))

        initiative_checkpoint_progress = cls(
            value=value,
            date=date,
            state=state,
            actual=actual,
            actual_on=actual_on,
            done_cnt=done_cnt,
            total_cnt=total_cnt,
        )

        initiative_checkpoint_progress.additional_properties = d
        return initiative_checkpoint_progress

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
