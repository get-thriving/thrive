from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.habit_repeats_strategy import HabitRepeatsStrategy
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.habit_synced_state import HabitSyncedState
    from ..models.recurring_task_gen_params import RecurringTaskGenParams
    from ..models.scheduling_params import SchedulingParams


T = TypeVar("T", bound="Habit")


@_attrs_define
class Habit:
    """A habit.

    Attributes:
        ref_id (str): A generic entity id.
        version (int):
        archived (bool):
        created_time (str): A timestamp in the application.
        last_modified_time (str): A timestamp in the application.
        name (str): The habit name.
        habit_collection_ref_id (str):
        aspect_ref_id (str): A generic entity id.
        is_key (bool):
        gen_params (RecurringTaskGenParams): Parameters for metric collection.
        scheduling_params (SchedulingParams): Parameters for scheduling the work an entity generates.
        suspended (bool):
        synced (HabitSyncedState): The fields of a habit that its inbox tasks are made from, as last synced.

            Exactly what the gen copies onto the tasks: the name, the gen params, whether
            it is key and how it repeats. Its scheduling params are not copied onto the
            tasks, nor is its life plan, so a change to them leaves the habit in sync.
        archival_reason (None | str | Unset):
        archived_time (None | str | Unset):
        chapter_ref_id (None | str | Unset):
        goal_ref_id (None | str | Unset):
        stack_ref_id (None | str | Unset):
        repeats_strategy (HabitRepeatsStrategy | None | Unset):
        repeats_in_period_count (int | None | Unset):
        sync_pending_since (None | str | Unset):
    """

    ref_id: str
    version: int
    archived: bool
    created_time: str
    last_modified_time: str
    name: str
    habit_collection_ref_id: str
    aspect_ref_id: str
    is_key: bool
    gen_params: RecurringTaskGenParams
    scheduling_params: SchedulingParams
    suspended: bool
    synced: HabitSyncedState
    archival_reason: None | str | Unset = UNSET
    archived_time: None | str | Unset = UNSET
    chapter_ref_id: None | str | Unset = UNSET
    goal_ref_id: None | str | Unset = UNSET
    stack_ref_id: None | str | Unset = UNSET
    repeats_strategy: HabitRepeatsStrategy | None | Unset = UNSET
    repeats_in_period_count: int | None | Unset = UNSET
    sync_pending_since: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ref_id = self.ref_id

        version = self.version

        archived = self.archived

        created_time = self.created_time

        last_modified_time = self.last_modified_time

        name = self.name

        habit_collection_ref_id = self.habit_collection_ref_id

        aspect_ref_id = self.aspect_ref_id

        is_key = self.is_key

        gen_params = self.gen_params.to_dict()

        scheduling_params = self.scheduling_params.to_dict()

        suspended = self.suspended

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

        chapter_ref_id: None | str | Unset
        if isinstance(self.chapter_ref_id, Unset):
            chapter_ref_id = UNSET
        else:
            chapter_ref_id = self.chapter_ref_id

        goal_ref_id: None | str | Unset
        if isinstance(self.goal_ref_id, Unset):
            goal_ref_id = UNSET
        else:
            goal_ref_id = self.goal_ref_id

        stack_ref_id: None | str | Unset
        if isinstance(self.stack_ref_id, Unset):
            stack_ref_id = UNSET
        else:
            stack_ref_id = self.stack_ref_id

        repeats_strategy: None | str | Unset
        if isinstance(self.repeats_strategy, Unset):
            repeats_strategy = UNSET
        elif isinstance(self.repeats_strategy, HabitRepeatsStrategy):
            repeats_strategy = self.repeats_strategy.value
        else:
            repeats_strategy = self.repeats_strategy

        repeats_in_period_count: int | None | Unset
        if isinstance(self.repeats_in_period_count, Unset):
            repeats_in_period_count = UNSET
        else:
            repeats_in_period_count = self.repeats_in_period_count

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
                "habit_collection_ref_id": habit_collection_ref_id,
                "aspect_ref_id": aspect_ref_id,
                "is_key": is_key,
                "gen_params": gen_params,
                "scheduling_params": scheduling_params,
                "suspended": suspended,
                "synced": synced,
            }
        )
        if archival_reason is not UNSET:
            field_dict["archival_reason"] = archival_reason
        if archived_time is not UNSET:
            field_dict["archived_time"] = archived_time
        if chapter_ref_id is not UNSET:
            field_dict["chapter_ref_id"] = chapter_ref_id
        if goal_ref_id is not UNSET:
            field_dict["goal_ref_id"] = goal_ref_id
        if stack_ref_id is not UNSET:
            field_dict["stack_ref_id"] = stack_ref_id
        if repeats_strategy is not UNSET:
            field_dict["repeats_strategy"] = repeats_strategy
        if repeats_in_period_count is not UNSET:
            field_dict["repeats_in_period_count"] = repeats_in_period_count
        if sync_pending_since is not UNSET:
            field_dict["sync_pending_since"] = sync_pending_since

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.habit_synced_state import HabitSyncedState  # noqa: PLC0415
        from ..models.recurring_task_gen_params import RecurringTaskGenParams  # noqa: PLC0415
        from ..models.scheduling_params import SchedulingParams  # noqa: PLC0415

        d = dict(src_dict)
        ref_id = d.pop("ref_id")

        version = d.pop("version")

        archived = d.pop("archived")

        created_time = d.pop("created_time")

        last_modified_time = d.pop("last_modified_time")

        name = d.pop("name")

        habit_collection_ref_id = d.pop("habit_collection_ref_id")

        aspect_ref_id = d.pop("aspect_ref_id")

        is_key = d.pop("is_key")

        gen_params = RecurringTaskGenParams.from_dict(d.pop("gen_params"))

        scheduling_params = SchedulingParams.from_dict(d.pop("scheduling_params"))

        suspended = d.pop("suspended")

        synced = HabitSyncedState.from_dict(d.pop("synced"))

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

        def _parse_chapter_ref_id(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        chapter_ref_id = _parse_chapter_ref_id(d.pop("chapter_ref_id", UNSET))

        def _parse_goal_ref_id(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        goal_ref_id = _parse_goal_ref_id(d.pop("goal_ref_id", UNSET))

        def _parse_stack_ref_id(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        stack_ref_id = _parse_stack_ref_id(d.pop("stack_ref_id", UNSET))

        def _parse_repeats_strategy(data: object) -> HabitRepeatsStrategy | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                repeats_strategy_type_0 = HabitRepeatsStrategy(data)

                return repeats_strategy_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(HabitRepeatsStrategy | None | Unset, data)

        repeats_strategy = _parse_repeats_strategy(d.pop("repeats_strategy", UNSET))

        def _parse_repeats_in_period_count(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        repeats_in_period_count = _parse_repeats_in_period_count(d.pop("repeats_in_period_count", UNSET))

        def _parse_sync_pending_since(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        sync_pending_since = _parse_sync_pending_since(d.pop("sync_pending_since", UNSET))

        habit = cls(
            ref_id=ref_id,
            version=version,
            archived=archived,
            created_time=created_time,
            last_modified_time=last_modified_time,
            name=name,
            habit_collection_ref_id=habit_collection_ref_id,
            aspect_ref_id=aspect_ref_id,
            is_key=is_key,
            gen_params=gen_params,
            scheduling_params=scheduling_params,
            suspended=suspended,
            synced=synced,
            archival_reason=archival_reason,
            archived_time=archived_time,
            chapter_ref_id=chapter_ref_id,
            goal_ref_id=goal_ref_id,
            stack_ref_id=stack_ref_id,
            repeats_strategy=repeats_strategy,
            repeats_in_period_count=repeats_in_period_count,
            sync_pending_since=sync_pending_since,
        )

        habit.additional_properties = d
        return habit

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
