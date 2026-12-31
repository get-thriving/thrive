from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.person_synced_state import PersonSyncedState
    from ..models.recurring_task_gen_params import RecurringTaskGenParams
    from ..models.scheduling_params import SchedulingParams


T = TypeVar("T", bound="Person")


@_attrs_define
class Person:
    """A person.

    Attributes:
        ref_id (str): A generic entity id.
        version (int):
        archived (bool):
        created_time (str): A timestamp in the application.
        last_modified_time (str): A timestamp in the application.
        name (str): The name for an entity which acts as both name and unique identifier.
        prm_ref_id (str):
        scheduling_params (SchedulingParams): Parameters for scheduling the work an entity generates.
        synced (PersonSyncedState): The fields of a person that its tasks are made from, as last synced.

            Its name, which is its contact's and is on its catch up tasks and those of
            its occasions, and its catch up params, whose absence means it has no
            catch up tasks. Its scheduling params are not copied onto the tasks, so a
            change to them leaves the person in sync.
        archival_reason (None | str | Unset):
        archived_time (None | str | Unset):
        catch_up_params (None | RecurringTaskGenParams | Unset):
        sync_pending_since (None | str | Unset):
    """

    ref_id: str
    version: int
    archived: bool
    created_time: str
    last_modified_time: str
    name: str
    prm_ref_id: str
    scheduling_params: SchedulingParams
    synced: PersonSyncedState
    archival_reason: None | str | Unset = UNSET
    archived_time: None | str | Unset = UNSET
    catch_up_params: None | RecurringTaskGenParams | Unset = UNSET
    sync_pending_since: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.recurring_task_gen_params import RecurringTaskGenParams  # noqa: PLC0415

        ref_id = self.ref_id

        version = self.version

        archived = self.archived

        created_time = self.created_time

        last_modified_time = self.last_modified_time

        name = self.name

        prm_ref_id = self.prm_ref_id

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

        catch_up_params: dict[str, Any] | None | Unset
        if isinstance(self.catch_up_params, Unset):
            catch_up_params = UNSET
        elif isinstance(self.catch_up_params, RecurringTaskGenParams):
            catch_up_params = self.catch_up_params.to_dict()
        else:
            catch_up_params = self.catch_up_params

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
                "prm_ref_id": prm_ref_id,
                "scheduling_params": scheduling_params,
                "synced": synced,
            }
        )
        if archival_reason is not UNSET:
            field_dict["archival_reason"] = archival_reason
        if archived_time is not UNSET:
            field_dict["archived_time"] = archived_time
        if catch_up_params is not UNSET:
            field_dict["catch_up_params"] = catch_up_params
        if sync_pending_since is not UNSET:
            field_dict["sync_pending_since"] = sync_pending_since

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.person_synced_state import PersonSyncedState  # noqa: PLC0415
        from ..models.recurring_task_gen_params import RecurringTaskGenParams  # noqa: PLC0415
        from ..models.scheduling_params import SchedulingParams  # noqa: PLC0415

        d = dict(src_dict)
        ref_id = d.pop("ref_id")

        version = d.pop("version")

        archived = d.pop("archived")

        created_time = d.pop("created_time")

        last_modified_time = d.pop("last_modified_time")

        name = d.pop("name")

        prm_ref_id = d.pop("prm_ref_id")

        scheduling_params = SchedulingParams.from_dict(d.pop("scheduling_params"))

        synced = PersonSyncedState.from_dict(d.pop("synced"))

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

        def _parse_catch_up_params(data: object) -> None | RecurringTaskGenParams | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                catch_up_params_type_0 = RecurringTaskGenParams.from_dict(data)

                return catch_up_params_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | RecurringTaskGenParams | Unset, data)

        catch_up_params = _parse_catch_up_params(d.pop("catch_up_params", UNSET))

        def _parse_sync_pending_since(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        sync_pending_since = _parse_sync_pending_since(d.pop("sync_pending_since", UNSET))

        person = cls(
            ref_id=ref_id,
            version=version,
            archived=archived,
            created_time=created_time,
            last_modified_time=last_modified_time,
            name=name,
            prm_ref_id=prm_ref_id,
            scheduling_params=scheduling_params,
            synced=synced,
            archival_reason=archival_reason,
            archived_time=archived_time,
            catch_up_params=catch_up_params,
            sync_pending_since=sync_pending_since,
        )

        person.additional_properties = d
        return person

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
