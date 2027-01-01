from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.initiative_home_widget_properties_kind import InitiativeHomeWidgetPropertiesKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="InitiativeHomeWidgetProperties")


@_attrs_define
class InitiativeHomeWidgetProperties:
    """The properties of an initiative home widget.

    The widget shows this one initiative in full, or nothing until one is chosen.

        Attributes:
            kind (InitiativeHomeWidgetPropertiesKind):
            initiative_ref_id (None | str | Unset):
    """

    kind: InitiativeHomeWidgetPropertiesKind
    initiative_ref_id: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        initiative_ref_id: None | str | Unset
        if isinstance(self.initiative_ref_id, Unset):
            initiative_ref_id = UNSET
        else:
            initiative_ref_id = self.initiative_ref_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
            }
        )
        if initiative_ref_id is not UNSET:
            field_dict["initiative_ref_id"] = initiative_ref_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = InitiativeHomeWidgetPropertiesKind(d.pop("kind"))

        def _parse_initiative_ref_id(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        initiative_ref_id = _parse_initiative_ref_id(d.pop("initiative_ref_id", UNSET))

        initiative_home_widget_properties = cls(
            kind=kind,
            initiative_ref_id=initiative_ref_id,
        )

        initiative_home_widget_properties.additional_properties = d
        return initiative_home_widget_properties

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
