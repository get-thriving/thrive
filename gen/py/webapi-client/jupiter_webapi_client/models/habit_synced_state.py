from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.habit_repeats_strategy import HabitRepeatsStrategy
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.recurring_task_gen_params import RecurringTaskGenParams


T = TypeVar("T", bound="HabitSyncedState")


@_attrs_define
class HabitSyncedState:
    """The fields of a habit that its inbox tasks are made from, as last synced.

    Exactly what the gen copies onto the tasks: the name, the gen params, whether
    it is key and how it repeats. Its scheduling params are not copied onto the
    tasks, nor is its life plan, so a change to them leaves the habit in sync.

        Attributes:
            name (str): The habit name.
            is_key (bool):
            gen_params (RecurringTaskGenParams): Parameters for metric collection.
            synced_time (str): A timestamp in the application.
            repeats_strategy (HabitRepeatsStrategy | None | Unset):
            repeats_in_period_count (int | None | Unset):
    """

    name: str
    is_key: bool
    gen_params: RecurringTaskGenParams
    synced_time: str
    repeats_strategy: HabitRepeatsStrategy | None | Unset = UNSET
    repeats_in_period_count: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        is_key = self.is_key

        gen_params = self.gen_params.to_dict()

        synced_time = self.synced_time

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

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "is_key": is_key,
                "gen_params": gen_params,
                "synced_time": synced_time,
            }
        )
        if repeats_strategy is not UNSET:
            field_dict["repeats_strategy"] = repeats_strategy
        if repeats_in_period_count is not UNSET:
            field_dict["repeats_in_period_count"] = repeats_in_period_count

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.recurring_task_gen_params import RecurringTaskGenParams  # noqa: PLC0415

        d = dict(src_dict)
        name = d.pop("name")

        is_key = d.pop("is_key")

        gen_params = RecurringTaskGenParams.from_dict(d.pop("gen_params"))

        synced_time = d.pop("synced_time")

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

        habit_synced_state = cls(
            name=name,
            is_key=is_key,
            gen_params=gen_params,
            synced_time=synced_time,
            repeats_strategy=repeats_strategy,
            repeats_in_period_count=repeats_in_period_count,
        )

        habit_synced_state.additional_properties = d
        return habit_synced_state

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
