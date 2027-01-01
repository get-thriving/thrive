from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.initiative_measure_update_args_role import InitiativeMeasureUpdateArgsRole
    from ..models.initiative_measure_update_args_target import InitiativeMeasureUpdateArgsTarget


T = TypeVar("T", bound="InitiativeMeasureUpdateArgs")


@_attrs_define
class InitiativeMeasureUpdateArgs:
    """Initiative measure update args.

    Attributes:
        ref_id (str): A generic entity id.
        role (InitiativeMeasureUpdateArgsRole):
        target (InitiativeMeasureUpdateArgsTarget):
    """

    ref_id: str
    role: InitiativeMeasureUpdateArgsRole
    target: InitiativeMeasureUpdateArgsTarget
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ref_id = self.ref_id

        role = self.role.to_dict()

        target = self.target.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ref_id": ref_id,
                "role": role,
                "target": target,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.initiative_measure_update_args_role import InitiativeMeasureUpdateArgsRole  # noqa: PLC0415
        from ..models.initiative_measure_update_args_target import InitiativeMeasureUpdateArgsTarget  # noqa: PLC0415

        d = dict(src_dict)
        ref_id = d.pop("ref_id")

        role = InitiativeMeasureUpdateArgsRole.from_dict(d.pop("role"))

        target = InitiativeMeasureUpdateArgsTarget.from_dict(d.pop("target"))

        initiative_measure_update_args = cls(
            ref_id=ref_id,
            role=role,
            target=target,
        )

        initiative_measure_update_args.additional_properties = d
        return initiative_measure_update_args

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
