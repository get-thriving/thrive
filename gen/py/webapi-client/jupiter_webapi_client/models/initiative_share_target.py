from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.initiative_share_target_kind import InitiativeShareTargetKind

if TYPE_CHECKING:
    from ..models.initiative_checkpoint import InitiativeCheckpoint


T = TypeVar("T", bound="InitiativeShareTarget")


@_attrs_define
class InitiativeShareTarget:
    """How often to do a habit or chore, of the times it is due.

    The checkpoints are percents, each of the stretch since the one before.

        Attributes:
            kind (InitiativeShareTargetKind):
            checkpoints (list[InitiativeCheckpoint]):
    """

    kind: InitiativeShareTargetKind
    checkpoints: list[InitiativeCheckpoint]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        checkpoints = []
        for checkpoints_item_data in self.checkpoints:
            checkpoints_item = checkpoints_item_data.to_dict()
            checkpoints.append(checkpoints_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "checkpoints": checkpoints,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.initiative_checkpoint import InitiativeCheckpoint  # noqa: PLC0415

        d = dict(src_dict)
        kind = InitiativeShareTargetKind(d.pop("kind"))

        checkpoints = []
        _checkpoints = d.pop("checkpoints")
        for checkpoints_item_data in _checkpoints:
            checkpoints_item = InitiativeCheckpoint.from_dict(checkpoints_item_data)

            checkpoints.append(checkpoints_item)

        initiative_share_target = cls(
            kind=kind,
            checkpoints=checkpoints,
        )

        initiative_share_target.additional_properties = d
        return initiative_share_target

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
