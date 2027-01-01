from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.initiative_progress_state import InitiativeProgressState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.initiative_checkpoint_progress import InitiativeCheckpointProgress


T = TypeVar("T", bound="InitiativeMeasureProgress")


@_attrs_define
class InitiativeMeasureProgress:
    """How an outcome or an effort is going, in numbers.

    The percents, from 0 to 100, are for a bar and the tick on it. The current and
    expected values are the same two in the unit of the checkpoints. The start value is
    what a metric was when it began. The counts are what the current percent is of, and
    since is the day they are counted from, when that is not the start.

        Attributes:
            state (InitiativeProgressState): How an outcome or an effort is going.
            percent (float):
            checkpoints (list[InitiativeCheckpointProgress]):
            expected_percent (float | None | Unset):
            current (float | None | Unset):
            expected (float | None | Unset):
            start_value (float | None | Unset):
            since (None | str | Unset):
            done_cnt (int | None | Unset):
            total_cnt (int | None | Unset):
            holding_since (None | str | Unset):
            holding_until (None | str | Unset):
    """

    state: InitiativeProgressState
    percent: float
    checkpoints: list[InitiativeCheckpointProgress]
    expected_percent: float | None | Unset = UNSET
    current: float | None | Unset = UNSET
    expected: float | None | Unset = UNSET
    start_value: float | None | Unset = UNSET
    since: None | str | Unset = UNSET
    done_cnt: int | None | Unset = UNSET
    total_cnt: int | None | Unset = UNSET
    holding_since: None | str | Unset = UNSET
    holding_until: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        state = self.state.value

        percent = self.percent

        checkpoints = []
        for checkpoints_item_data in self.checkpoints:
            checkpoints_item = checkpoints_item_data.to_dict()
            checkpoints.append(checkpoints_item)

        expected_percent: float | None | Unset
        if isinstance(self.expected_percent, Unset):
            expected_percent = UNSET
        else:
            expected_percent = self.expected_percent

        current: float | None | Unset
        if isinstance(self.current, Unset):
            current = UNSET
        else:
            current = self.current

        expected: float | None | Unset
        if isinstance(self.expected, Unset):
            expected = UNSET
        else:
            expected = self.expected

        start_value: float | None | Unset
        if isinstance(self.start_value, Unset):
            start_value = UNSET
        else:
            start_value = self.start_value

        since: None | str | Unset
        if isinstance(self.since, Unset):
            since = UNSET
        else:
            since = self.since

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

        holding_since: None | str | Unset
        if isinstance(self.holding_since, Unset):
            holding_since = UNSET
        else:
            holding_since = self.holding_since

        holding_until: None | str | Unset
        if isinstance(self.holding_until, Unset):
            holding_until = UNSET
        else:
            holding_until = self.holding_until

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "state": state,
                "percent": percent,
                "checkpoints": checkpoints,
            }
        )
        if expected_percent is not UNSET:
            field_dict["expected_percent"] = expected_percent
        if current is not UNSET:
            field_dict["current"] = current
        if expected is not UNSET:
            field_dict["expected"] = expected
        if start_value is not UNSET:
            field_dict["start_value"] = start_value
        if since is not UNSET:
            field_dict["since"] = since
        if done_cnt is not UNSET:
            field_dict["done_cnt"] = done_cnt
        if total_cnt is not UNSET:
            field_dict["total_cnt"] = total_cnt
        if holding_since is not UNSET:
            field_dict["holding_since"] = holding_since
        if holding_until is not UNSET:
            field_dict["holding_until"] = holding_until

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.initiative_checkpoint_progress import InitiativeCheckpointProgress  # noqa: PLC0415

        d = dict(src_dict)
        state = InitiativeProgressState(d.pop("state"))

        percent = d.pop("percent")

        checkpoints = []
        _checkpoints = d.pop("checkpoints")
        for checkpoints_item_data in _checkpoints:
            checkpoints_item = InitiativeCheckpointProgress.from_dict(checkpoints_item_data)

            checkpoints.append(checkpoints_item)

        def _parse_expected_percent(data: object) -> float | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(float | None | Unset, data)

        expected_percent = _parse_expected_percent(d.pop("expected_percent", UNSET))

        def _parse_current(data: object) -> float | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(float | None | Unset, data)

        current = _parse_current(d.pop("current", UNSET))

        def _parse_expected(data: object) -> float | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(float | None | Unset, data)

        expected = _parse_expected(d.pop("expected", UNSET))

        def _parse_start_value(data: object) -> float | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(float | None | Unset, data)

        start_value = _parse_start_value(d.pop("start_value", UNSET))

        def _parse_since(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        since = _parse_since(d.pop("since", UNSET))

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

        def _parse_holding_since(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        holding_since = _parse_holding_since(d.pop("holding_since", UNSET))

        def _parse_holding_until(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        holding_until = _parse_holding_until(d.pop("holding_until", UNSET))

        initiative_measure_progress = cls(
            state=state,
            percent=percent,
            checkpoints=checkpoints,
            expected_percent=expected_percent,
            current=current,
            expected=expected,
            start_value=start_value,
            since=since,
            done_cnt=done_cnt,
            total_cnt=total_cnt,
            holding_since=holding_since,
            holding_until=holding_until,
        )

        initiative_measure_progress.additional_properties = d
        return initiative_measure_progress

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
