from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.initiative_big_plan_target import InitiativeBigPlanTarget
    from ..models.initiative_metric_target import InitiativeMetricTarget
    from ..models.initiative_share_target import InitiativeShareTarget
    from ..models.initiative_smart_list_target import InitiativeSmartListTarget
    from ..models.initiative_times_target import InitiativeTimesTarget


T = TypeVar("T", bound="InitiativeMeasureUpdateArgsTarget")


@_attrs_define
class InitiativeMeasureUpdateArgsTarget:
    """
    Attributes:
        should_change (bool):
        value (InitiativeBigPlanTarget | InitiativeMetricTarget | InitiativeShareTarget | InitiativeSmartListTarget |
            InitiativeTimesTarget | Unset):
    """

    should_change: bool
    value: (
        InitiativeBigPlanTarget
        | InitiativeMetricTarget
        | InitiativeShareTarget
        | InitiativeSmartListTarget
        | InitiativeTimesTarget
        | Unset
    ) = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.initiative_metric_target import InitiativeMetricTarget  # noqa: PLC0415
        from ..models.initiative_share_target import InitiativeShareTarget  # noqa: PLC0415
        from ..models.initiative_smart_list_target import InitiativeSmartListTarget  # noqa: PLC0415
        from ..models.initiative_times_target import InitiativeTimesTarget  # noqa: PLC0415

        should_change = self.should_change

        value: dict[str, Any] | Unset
        if isinstance(self.value, Unset):
            value = UNSET
        elif isinstance(self.value, InitiativeMetricTarget):
            value = self.value.to_dict()
        elif isinstance(self.value, InitiativeSmartListTarget):
            value = self.value.to_dict()
        elif isinstance(self.value, InitiativeShareTarget):
            value = self.value.to_dict()
        elif isinstance(self.value, InitiativeTimesTarget):
            value = self.value.to_dict()
        else:
            value = self.value.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "should_change": should_change,
            }
        )
        if value is not UNSET:
            field_dict["value"] = value

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.initiative_big_plan_target import InitiativeBigPlanTarget  # noqa: PLC0415
        from ..models.initiative_metric_target import InitiativeMetricTarget  # noqa: PLC0415
        from ..models.initiative_share_target import InitiativeShareTarget  # noqa: PLC0415
        from ..models.initiative_smart_list_target import InitiativeSmartListTarget  # noqa: PLC0415
        from ..models.initiative_times_target import InitiativeTimesTarget  # noqa: PLC0415

        d = dict(src_dict)
        should_change = d.pop("should_change")

        def _parse_value(
            data: object,
        ) -> (
            InitiativeBigPlanTarget
            | InitiativeMetricTarget
            | InitiativeShareTarget
            | InitiativeSmartListTarget
            | InitiativeTimesTarget
            | Unset
        ):
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                value_type_0 = InitiativeMetricTarget.from_dict(data)

                return value_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                value_type_1 = InitiativeSmartListTarget.from_dict(data)

                return value_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                value_type_2 = InitiativeShareTarget.from_dict(data)

                return value_type_2
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                value_type_3 = InitiativeTimesTarget.from_dict(data)

                return value_type_3
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            if not isinstance(data, dict):
                raise TypeError()
            value_type_4 = InitiativeBigPlanTarget.from_dict(data)

            return value_type_4

        value = _parse_value(d.pop("value", UNSET))

        initiative_measure_update_args_target = cls(
            should_change=should_change,
            value=value,
        )

        initiative_measure_update_args_target.additional_properties = d
        return initiative_measure_update_args_target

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
