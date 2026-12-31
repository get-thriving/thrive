from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.occasion import Occasion


T = TypeVar("T", bound="OccasionUpdateResult")


@_attrs_define
class OccasionUpdateResult:
    """OccasionUpdate result.

    Attributes:
        updated_occasion (Occasion): An occasion.
    """

    updated_occasion: Occasion
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        updated_occasion = self.updated_occasion.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "updated_occasion": updated_occasion,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.occasion import Occasion  # noqa: PLC0415

        d = dict(src_dict)
        updated_occasion = Occasion.from_dict(d.pop("updated_occasion"))

        occasion_update_result = cls(
            updated_occasion=updated_occasion,
        )

        occasion_update_result.additional_properties = d
        return occasion_update_result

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
