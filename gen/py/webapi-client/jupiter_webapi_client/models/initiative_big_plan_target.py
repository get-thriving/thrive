from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.initiative_big_plan_target_kind import InitiativeBigPlanTargetKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="InitiativeBigPlanTarget")


@_attrs_define
class InitiativeBigPlanTarget:
    """When to have a big plan done by.

    Without a day it is the end of the initiative, and moves with it. It has no
    checkpoints, as a big plan has milestones of its own.

        Attributes:
            kind (InitiativeBigPlanTargetKind):
            date (None | str | Unset):
    """

    kind: InitiativeBigPlanTargetKind
    date: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        date: None | str | Unset
        if isinstance(self.date, Unset):
            date = UNSET
        else:
            date = self.date

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
            }
        )
        if date is not UNSET:
            field_dict["date"] = date

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = InitiativeBigPlanTargetKind(d.pop("kind"))

        def _parse_date(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        date = _parse_date(d.pop("date", UNSET))

        initiative_big_plan_target = cls(
            kind=kind,
            date=date,
        )

        initiative_big_plan_target.additional_properties = d
        return initiative_big_plan_target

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
