from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.initiative_update_args_aspect_ref_id import InitiativeUpdateArgsAspectRefId
    from ..models.initiative_update_args_chapter_ref_id import InitiativeUpdateArgsChapterRefId
    from ..models.initiative_update_args_end_date import InitiativeUpdateArgsEndDate
    from ..models.initiative_update_args_goal_ref_id import InitiativeUpdateArgsGoalRefId
    from ..models.initiative_update_args_is_key import InitiativeUpdateArgsIsKey
    from ..models.initiative_update_args_name import InitiativeUpdateArgsName
    from ..models.initiative_update_args_start_date import InitiativeUpdateArgsStartDate
    from ..models.initiative_update_args_status import InitiativeUpdateArgsStatus


T = TypeVar("T", bound="InitiativeUpdateArgs")


@_attrs_define
class InitiativeUpdateArgs:
    """Initiative update args.

    Attributes:
        ref_id (str): A generic entity id.
        name (InitiativeUpdateArgsName):
        status (InitiativeUpdateArgsStatus):
        aspect_ref_id (InitiativeUpdateArgsAspectRefId):
        chapter_ref_id (InitiativeUpdateArgsChapterRefId):
        goal_ref_id (InitiativeUpdateArgsGoalRefId):
        is_key (InitiativeUpdateArgsIsKey):
        start_date (InitiativeUpdateArgsStartDate):
        end_date (InitiativeUpdateArgsEndDate):
    """

    ref_id: str
    name: InitiativeUpdateArgsName
    status: InitiativeUpdateArgsStatus
    aspect_ref_id: InitiativeUpdateArgsAspectRefId
    chapter_ref_id: InitiativeUpdateArgsChapterRefId
    goal_ref_id: InitiativeUpdateArgsGoalRefId
    is_key: InitiativeUpdateArgsIsKey
    start_date: InitiativeUpdateArgsStartDate
    end_date: InitiativeUpdateArgsEndDate
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ref_id = self.ref_id

        name = self.name.to_dict()

        status = self.status.to_dict()

        aspect_ref_id = self.aspect_ref_id.to_dict()

        chapter_ref_id = self.chapter_ref_id.to_dict()

        goal_ref_id = self.goal_ref_id.to_dict()

        is_key = self.is_key.to_dict()

        start_date = self.start_date.to_dict()

        end_date = self.end_date.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ref_id": ref_id,
                "name": name,
                "status": status,
                "aspect_ref_id": aspect_ref_id,
                "chapter_ref_id": chapter_ref_id,
                "goal_ref_id": goal_ref_id,
                "is_key": is_key,
                "start_date": start_date,
                "end_date": end_date,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.initiative_update_args_aspect_ref_id import InitiativeUpdateArgsAspectRefId  # noqa: PLC0415
        from ..models.initiative_update_args_chapter_ref_id import InitiativeUpdateArgsChapterRefId  # noqa: PLC0415
        from ..models.initiative_update_args_end_date import InitiativeUpdateArgsEndDate  # noqa: PLC0415
        from ..models.initiative_update_args_goal_ref_id import InitiativeUpdateArgsGoalRefId  # noqa: PLC0415
        from ..models.initiative_update_args_is_key import InitiativeUpdateArgsIsKey  # noqa: PLC0415
        from ..models.initiative_update_args_name import InitiativeUpdateArgsName  # noqa: PLC0415
        from ..models.initiative_update_args_start_date import InitiativeUpdateArgsStartDate  # noqa: PLC0415
        from ..models.initiative_update_args_status import InitiativeUpdateArgsStatus  # noqa: PLC0415

        d = dict(src_dict)
        ref_id = d.pop("ref_id")

        name = InitiativeUpdateArgsName.from_dict(d.pop("name"))

        status = InitiativeUpdateArgsStatus.from_dict(d.pop("status"))

        aspect_ref_id = InitiativeUpdateArgsAspectRefId.from_dict(d.pop("aspect_ref_id"))

        chapter_ref_id = InitiativeUpdateArgsChapterRefId.from_dict(d.pop("chapter_ref_id"))

        goal_ref_id = InitiativeUpdateArgsGoalRefId.from_dict(d.pop("goal_ref_id"))

        is_key = InitiativeUpdateArgsIsKey.from_dict(d.pop("is_key"))

        start_date = InitiativeUpdateArgsStartDate.from_dict(d.pop("start_date"))

        end_date = InitiativeUpdateArgsEndDate.from_dict(d.pop("end_date"))

        initiative_update_args = cls(
            ref_id=ref_id,
            name=name,
            status=status,
            aspect_ref_id=aspect_ref_id,
            chapter_ref_id=chapter_ref_id,
            goal_ref_id=goal_ref_id,
            is_key=is_key,
            start_date=start_date,
            end_date=end_date,
        )

        initiative_update_args.additional_properties = d
        return initiative_update_args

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
