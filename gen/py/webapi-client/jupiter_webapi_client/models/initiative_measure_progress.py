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
    expected values are the same two in the unit of the checkpoints.

        Attributes:
            state (InitiativeProgressState): How an outcome or an effort is going.
            percent (float):
            checkpoints (list[InitiativeCheckpointProgress]):
            expected_percent (float | None | Unset):
            current (float | None | Unset):
            expected (float | None | Unset):
            holding_since (None | str | Unset):
            holding_until (None | str | Unset):
    """

    state: InitiativeProgressState
    percent: float
    checkpoints: list[InitiativeCheckpointProgress]
    expected_percent: float | None | Unset = UNSET
    current: float | None | Unset = UNSET
    expected: float | None | Unset = UNSET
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
