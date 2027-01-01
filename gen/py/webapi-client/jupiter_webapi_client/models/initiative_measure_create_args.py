from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.initiative_measure_role import InitiativeMeasureRole
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.initiative_big_plan_target import InitiativeBigPlanTarget
    from ..models.initiative_metric_target import InitiativeMetricTarget
    from ..models.initiative_share_target import InitiativeShareTarget
    from ..models.initiative_smart_list_target import InitiativeSmartListTarget
    from ..models.initiative_times_target import InitiativeTimesTarget


T = TypeVar("T", bound="InitiativeMeasureCreateArgs")


@_attrs_define
class InitiativeMeasureCreateArgs:
    """Initiative measure create args.

    Without a role it gets the one its kind has a bias for.

        Attributes:
            initiative_ref_id (str): A generic entity id.
            subject (str): A reference combining an entity kind, a purpose, and an entity id.
            target (InitiativeBigPlanTarget | InitiativeMetricTarget | InitiativeShareTarget | InitiativeSmartListTarget |
                InitiativeTimesTarget):
            role (InitiativeMeasureRole | None | Unset):
    """

    initiative_ref_id: str
    subject: str
    target: (
        InitiativeBigPlanTarget
        | InitiativeMetricTarget
        | InitiativeShareTarget
        | InitiativeSmartListTarget
        | InitiativeTimesTarget
    )
    role: InitiativeMeasureRole | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.initiative_metric_target import InitiativeMetricTarget  # noqa: PLC0415
        from ..models.initiative_share_target import InitiativeShareTarget  # noqa: PLC0415
        from ..models.initiative_smart_list_target import InitiativeSmartListTarget  # noqa: PLC0415
        from ..models.initiative_times_target import InitiativeTimesTarget  # noqa: PLC0415

        initiative_ref_id = self.initiative_ref_id

        subject = self.subject

        target: dict[str, Any]
        if isinstance(self.target, InitiativeMetricTarget):
            target = self.target.to_dict()
        elif isinstance(self.target, InitiativeSmartListTarget):
            target = self.target.to_dict()
        elif isinstance(self.target, InitiativeShareTarget):
            target = self.target.to_dict()
        elif isinstance(self.target, InitiativeTimesTarget):
            target = self.target.to_dict()
        else:
            target = self.target.to_dict()

        role: None | str | Unset
        if isinstance(self.role, Unset):
            role = UNSET
        elif isinstance(self.role, InitiativeMeasureRole):
            role = self.role.value
        else:
            role = self.role

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "initiative_ref_id": initiative_ref_id,
                "subject": subject,
                "target": target,
            }
        )
        if role is not UNSET:
            field_dict["role"] = role

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.initiative_big_plan_target import InitiativeBigPlanTarget  # noqa: PLC0415
        from ..models.initiative_metric_target import InitiativeMetricTarget  # noqa: PLC0415
        from ..models.initiative_share_target import InitiativeShareTarget  # noqa: PLC0415
        from ..models.initiative_smart_list_target import InitiativeSmartListTarget  # noqa: PLC0415
        from ..models.initiative_times_target import InitiativeTimesTarget  # noqa: PLC0415

        d = dict(src_dict)
        initiative_ref_id = d.pop("initiative_ref_id")

        subject = d.pop("subject")

        def _parse_target(
            data: object,
        ) -> (
            InitiativeBigPlanTarget
            | InitiativeMetricTarget
            | InitiativeShareTarget
            | InitiativeSmartListTarget
            | InitiativeTimesTarget
        ):
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                target_type_0 = InitiativeMetricTarget.from_dict(data)

                return target_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                target_type_1 = InitiativeSmartListTarget.from_dict(data)

                return target_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                target_type_2 = InitiativeShareTarget.from_dict(data)

                return target_type_2
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                target_type_3 = InitiativeTimesTarget.from_dict(data)

                return target_type_3
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            if not isinstance(data, dict):
                raise TypeError()
            target_type_4 = InitiativeBigPlanTarget.from_dict(data)

            return target_type_4

        target = _parse_target(d.pop("target"))

        def _parse_role(data: object) -> InitiativeMeasureRole | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                role_type_0 = InitiativeMeasureRole(data)

                return role_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(InitiativeMeasureRole | None | Unset, data)

        role = _parse_role(d.pop("role", UNSET))

        initiative_measure_create_args = cls(
            initiative_ref_id=initiative_ref_id,
            subject=subject,
            target=target,
            role=role,
        )

        initiative_measure_create_args.additional_properties = d
        return initiative_measure_create_args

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
