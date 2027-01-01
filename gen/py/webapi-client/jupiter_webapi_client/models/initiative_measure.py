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


T = TypeVar("T", bound="InitiativeMeasure")


@_attrs_define
class InitiativeMeasure:
    """An outcome or an effort of an initiative, and what is wanted of it.

    Its subject is a metric, smart list, big plan, habit or chore, which it does
    not own.

        Attributes:
            ref_id (str): A generic entity id.
            version (int):
            archived (bool):
            created_time (str): A timestamp in the application.
            last_modified_time (str): A timestamp in the application.
            name (str): The name for an entity which acts as both name and unique identifier.
            initiative_ref_id (str):
            role (InitiativeMeasureRole): The role something has in an initiative.
            subject (str): A reference combining an entity kind, a purpose, and an entity id.
            target (InitiativeBigPlanTarget | InitiativeMetricTarget | InitiativeShareTarget | InitiativeSmartListTarget |
                InitiativeTimesTarget):
            archival_reason (None | str | Unset):
            archived_time (None | str | Unset):
    """

    ref_id: str
    version: int
    archived: bool
    created_time: str
    last_modified_time: str
    name: str
    initiative_ref_id: str
    role: InitiativeMeasureRole
    subject: str
    target: (
        InitiativeBigPlanTarget
        | InitiativeMetricTarget
        | InitiativeShareTarget
        | InitiativeSmartListTarget
        | InitiativeTimesTarget
    )
    archival_reason: None | str | Unset = UNSET
    archived_time: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.initiative_metric_target import InitiativeMetricTarget  # noqa: PLC0415
        from ..models.initiative_share_target import InitiativeShareTarget  # noqa: PLC0415
        from ..models.initiative_smart_list_target import InitiativeSmartListTarget  # noqa: PLC0415
        from ..models.initiative_times_target import InitiativeTimesTarget  # noqa: PLC0415

        ref_id = self.ref_id

        version = self.version

        archived = self.archived

        created_time = self.created_time

        last_modified_time = self.last_modified_time

        name = self.name

        initiative_ref_id = self.initiative_ref_id

        role = self.role.value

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

        archival_reason: None | str | Unset
        if isinstance(self.archival_reason, Unset):
            archival_reason = UNSET
        else:
            archival_reason = self.archival_reason

        archived_time: None | str | Unset
        if isinstance(self.archived_time, Unset):
            archived_time = UNSET
        else:
            archived_time = self.archived_time

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ref_id": ref_id,
                "version": version,
                "archived": archived,
                "created_time": created_time,
                "last_modified_time": last_modified_time,
                "name": name,
                "initiative_ref_id": initiative_ref_id,
                "role": role,
                "subject": subject,
                "target": target,
            }
        )
        if archival_reason is not UNSET:
            field_dict["archival_reason"] = archival_reason
        if archived_time is not UNSET:
            field_dict["archived_time"] = archived_time

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.initiative_big_plan_target import InitiativeBigPlanTarget  # noqa: PLC0415
        from ..models.initiative_metric_target import InitiativeMetricTarget  # noqa: PLC0415
        from ..models.initiative_share_target import InitiativeShareTarget  # noqa: PLC0415
        from ..models.initiative_smart_list_target import InitiativeSmartListTarget  # noqa: PLC0415
        from ..models.initiative_times_target import InitiativeTimesTarget  # noqa: PLC0415

        d = dict(src_dict)
        ref_id = d.pop("ref_id")

        version = d.pop("version")

        archived = d.pop("archived")

        created_time = d.pop("created_time")

        last_modified_time = d.pop("last_modified_time")

        name = d.pop("name")

        initiative_ref_id = d.pop("initiative_ref_id")

        role = InitiativeMeasureRole(d.pop("role"))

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

        def _parse_archival_reason(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        archival_reason = _parse_archival_reason(d.pop("archival_reason", UNSET))

        def _parse_archived_time(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        archived_time = _parse_archived_time(d.pop("archived_time", UNSET))

        initiative_measure = cls(
            ref_id=ref_id,
            version=version,
            archived=archived,
            created_time=created_time,
            last_modified_time=last_modified_time,
            name=name,
            initiative_ref_id=initiative_ref_id,
            role=role,
            subject=subject,
            target=target,
            archival_reason=archival_reason,
            archived_time=archived_time,
        )

        initiative_measure.additional_properties = d
        return initiative_measure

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
