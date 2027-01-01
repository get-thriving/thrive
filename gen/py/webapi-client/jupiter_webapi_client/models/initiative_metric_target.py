from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.initiative_metric_target_kind import InitiativeMetricTargetKind
from ..models.initiative_target_side import InitiativeTargetSide
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.initiative_checkpoint import InitiativeCheckpoint


T = TypeVar("T", bound="InitiativeMetricTarget")


@_attrs_define
class InitiativeMetricTarget:
    """Where a metric should get to.

    The checkpoints are values of the metric. The last one can be one to hold for
    some months, once it is reached.

        Attributes:
            kind (InitiativeMetricTargetKind):
            side (InitiativeTargetSide): The side of a value to be on.
            checkpoints (list[InitiativeCheckpoint]):
            hold_for_months (int | None | Unset):
    """

    kind: InitiativeMetricTargetKind
    side: InitiativeTargetSide
    checkpoints: list[InitiativeCheckpoint]
    hold_for_months: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        side = self.side.value

        checkpoints = []
        for checkpoints_item_data in self.checkpoints:
            checkpoints_item = checkpoints_item_data.to_dict()
            checkpoints.append(checkpoints_item)

        hold_for_months: int | None | Unset
        if isinstance(self.hold_for_months, Unset):
            hold_for_months = UNSET
        else:
            hold_for_months = self.hold_for_months

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "side": side,
                "checkpoints": checkpoints,
            }
        )
        if hold_for_months is not UNSET:
            field_dict["hold_for_months"] = hold_for_months

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.initiative_checkpoint import InitiativeCheckpoint  # noqa: PLC0415

        d = dict(src_dict)
        kind = InitiativeMetricTargetKind(d.pop("kind"))

        side = InitiativeTargetSide(d.pop("side"))

        checkpoints = []
        _checkpoints = d.pop("checkpoints")
        for checkpoints_item_data in _checkpoints:
            checkpoints_item = InitiativeCheckpoint.from_dict(checkpoints_item_data)

            checkpoints.append(checkpoints_item)

        def _parse_hold_for_months(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        hold_for_months = _parse_hold_for_months(d.pop("hold_for_months", UNSET))

        initiative_metric_target = cls(
            kind=kind,
            side=side,
            checkpoints=checkpoints,
            hold_for_months=hold_for_months,
        )

        initiative_metric_target.additional_properties = d
        return initiative_metric_target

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
