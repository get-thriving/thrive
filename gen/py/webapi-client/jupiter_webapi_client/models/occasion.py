from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.occasion_kind import OccasionKind
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.occasion_synced_state import OccasionSyncedState
    from ..models.scheduling_params import SchedulingParams


T = TypeVar("T", bound="Occasion")


@_attrs_define
class Occasion:
    """An occasion.

    Attributes:
        ref_id (str): A generic entity id.
        version (int):
        archived (bool):
        created_time (str): A timestamp in the application.
        last_modified_time (str): A timestamp in the application.
        name (str): The name of an occasion.
        person_ref_id (str):
        kind (OccasionKind): The kind of an occasion.
        date (str): The birthday of a person.
        scheduling_params (SchedulingParams): Parameters for scheduling the work an entity generates.
        synced (OccasionSyncedState): The fields of an occasion that its tasks and blocks are made from.

            Its name, kind and date, as last synced. Its scheduling params are not
            copied onto them, so a change to them leaves the occasion in sync.
        archival_reason (None | str | Unset):
        archived_time (None | str | Unset):
        sync_pending_since (None | str | Unset):
    """

    ref_id: str
    version: int
    archived: bool
    created_time: str
    last_modified_time: str
    name: str
    person_ref_id: str
    kind: OccasionKind
    date: str
    scheduling_params: SchedulingParams
    synced: OccasionSyncedState
    archival_reason: None | str | Unset = UNSET
    archived_time: None | str | Unset = UNSET
    sync_pending_since: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ref_id = self.ref_id

        version = self.version

        archived = self.archived

        created_time = self.created_time

        last_modified_time = self.last_modified_time

        name = self.name

        person_ref_id = self.person_ref_id

        kind = self.kind.value

        date = self.date

        scheduling_params = self.scheduling_params.to_dict()

        synced = self.synced.to_dict()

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

        sync_pending_since: None | str | Unset
        if isinstance(self.sync_pending_since, Unset):
            sync_pending_since = UNSET
        else:
            sync_pending_since = self.sync_pending_since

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
                "person_ref_id": person_ref_id,
                "kind": kind,
                "date": date,
                "scheduling_params": scheduling_params,
                "synced": synced,
            }
        )
        if archival_reason is not UNSET:
            field_dict["archival_reason"] = archival_reason
        if archived_time is not UNSET:
            field_dict["archived_time"] = archived_time
        if sync_pending_since is not UNSET:
            field_dict["sync_pending_since"] = sync_pending_since

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.occasion_synced_state import OccasionSyncedState  # noqa: PLC0415
        from ..models.scheduling_params import SchedulingParams  # noqa: PLC0415

        d = dict(src_dict)
        ref_id = d.pop("ref_id")

        version = d.pop("version")

        archived = d.pop("archived")

        created_time = d.pop("created_time")

        last_modified_time = d.pop("last_modified_time")

        name = d.pop("name")

        person_ref_id = d.pop("person_ref_id")

        kind = OccasionKind(d.pop("kind"))

        date = d.pop("date")

        scheduling_params = SchedulingParams.from_dict(d.pop("scheduling_params"))

        synced = OccasionSyncedState.from_dict(d.pop("synced"))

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

        def _parse_sync_pending_since(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        sync_pending_since = _parse_sync_pending_since(d.pop("sync_pending_since", UNSET))

        occasion = cls(
            ref_id=ref_id,
            version=version,
            archived=archived,
            created_time=created_time,
            last_modified_time=last_modified_time,
            name=name,
            person_ref_id=person_ref_id,
            kind=kind,
            date=date,
            scheduling_params=scheduling_params,
            synced=synced,
            archival_reason=archival_reason,
            archived_time=archived_time,
            sync_pending_since=sync_pending_since,
        )

        occasion.additional_properties = d
        return occasion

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
