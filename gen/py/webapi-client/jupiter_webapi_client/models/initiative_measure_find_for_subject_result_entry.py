from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.initiative import Initiative
    from ..models.initiative_measure_entry import InitiativeMeasureEntry


T = TypeVar("T", bound="InitiativeMeasureFindForSubjectResultEntry")


@_attrs_define
class InitiativeMeasureFindForSubjectResultEntry:
    """An initiative the subject is in, and how the subject is going there.

    Attributes:
        initiative (Initiative): A plan bigger than a big plan, and more concrete than a goal of the life plan.
        measure (InitiativeMeasureEntry): An outcome or an effort with what it is of and how it is going.

            One of the subjects is there, with the progress, unless the user can no longer
            see it. Then there is only the measure.
    """

    initiative: Initiative
    measure: InitiativeMeasureEntry
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        initiative = self.initiative.to_dict()

        measure = self.measure.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "initiative": initiative,
                "measure": measure,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.initiative import Initiative  # noqa: PLC0415
        from ..models.initiative_measure_entry import InitiativeMeasureEntry  # noqa: PLC0415

        d = dict(src_dict)
        initiative = Initiative.from_dict(d.pop("initiative"))

        measure = InitiativeMeasureEntry.from_dict(d.pop("measure"))

        initiative_measure_find_for_subject_result_entry = cls(
            initiative=initiative,
            measure=measure,
        )

        initiative_measure_find_for_subject_result_entry.additional_properties = d
        return initiative_measure_find_for_subject_result_entry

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
