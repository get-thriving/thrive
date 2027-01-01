from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.big_plan import BigPlan
    from ..models.chore import Chore
    from ..models.habit import Habit
    from ..models.initiative_measure import InitiativeMeasure
    from ..models.initiative_measure_progress import InitiativeMeasureProgress
    from ..models.metric import Metric
    from ..models.smart_list import SmartList


T = TypeVar("T", bound="InitiativeMeasureEntry")


@_attrs_define
class InitiativeMeasureEntry:
    """An outcome or an effort with what it is of and how it is going.

    One of the subjects is there, with the progress, unless the user can no longer
    see it. Then there is only the measure.

        Attributes:
            measure (InitiativeMeasure): An outcome or an effort of an initiative, and what is wanted of it.

                Its subject is a metric, smart list, big plan, habit or chore, which it does
                not own.
            metric (Metric | None | Unset):
            smart_list (None | SmartList | Unset):
            big_plan (BigPlan | None | Unset):
            habit (Habit | None | Unset):
            chore (Chore | None | Unset):
            progress (InitiativeMeasureProgress | None | Unset):
    """

    measure: InitiativeMeasure
    metric: Metric | None | Unset = UNSET
    smart_list: None | SmartList | Unset = UNSET
    big_plan: BigPlan | None | Unset = UNSET
    habit: Habit | None | Unset = UNSET
    chore: Chore | None | Unset = UNSET
    progress: InitiativeMeasureProgress | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.big_plan import BigPlan  # noqa: PLC0415
        from ..models.chore import Chore  # noqa: PLC0415
        from ..models.habit import Habit  # noqa: PLC0415
        from ..models.initiative_measure_progress import InitiativeMeasureProgress  # noqa: PLC0415
        from ..models.metric import Metric  # noqa: PLC0415
        from ..models.smart_list import SmartList  # noqa: PLC0415

        measure = self.measure.to_dict()

        metric: dict[str, Any] | None | Unset
        if isinstance(self.metric, Unset):
            metric = UNSET
        elif isinstance(self.metric, Metric):
            metric = self.metric.to_dict()
        else:
            metric = self.metric

        smart_list: dict[str, Any] | None | Unset
        if isinstance(self.smart_list, Unset):
            smart_list = UNSET
        elif isinstance(self.smart_list, SmartList):
            smart_list = self.smart_list.to_dict()
        else:
            smart_list = self.smart_list

        big_plan: dict[str, Any] | None | Unset
        if isinstance(self.big_plan, Unset):
            big_plan = UNSET
        elif isinstance(self.big_plan, BigPlan):
            big_plan = self.big_plan.to_dict()
        else:
            big_plan = self.big_plan

        habit: dict[str, Any] | None | Unset
        if isinstance(self.habit, Unset):
            habit = UNSET
        elif isinstance(self.habit, Habit):
            habit = self.habit.to_dict()
        else:
            habit = self.habit

        chore: dict[str, Any] | None | Unset
        if isinstance(self.chore, Unset):
            chore = UNSET
        elif isinstance(self.chore, Chore):
            chore = self.chore.to_dict()
        else:
            chore = self.chore

        progress: dict[str, Any] | None | Unset
        if isinstance(self.progress, Unset):
            progress = UNSET
        elif isinstance(self.progress, InitiativeMeasureProgress):
            progress = self.progress.to_dict()
        else:
            progress = self.progress

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "measure": measure,
            }
        )
        if metric is not UNSET:
            field_dict["metric"] = metric
        if smart_list is not UNSET:
            field_dict["smart_list"] = smart_list
        if big_plan is not UNSET:
            field_dict["big_plan"] = big_plan
        if habit is not UNSET:
            field_dict["habit"] = habit
        if chore is not UNSET:
            field_dict["chore"] = chore
        if progress is not UNSET:
            field_dict["progress"] = progress

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.big_plan import BigPlan  # noqa: PLC0415
        from ..models.chore import Chore  # noqa: PLC0415
        from ..models.habit import Habit  # noqa: PLC0415
        from ..models.initiative_measure import InitiativeMeasure  # noqa: PLC0415
        from ..models.initiative_measure_progress import InitiativeMeasureProgress  # noqa: PLC0415
        from ..models.metric import Metric  # noqa: PLC0415
        from ..models.smart_list import SmartList  # noqa: PLC0415

        d = dict(src_dict)
        measure = InitiativeMeasure.from_dict(d.pop("measure"))

        def _parse_metric(data: object) -> Metric | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                metric_type_0 = Metric.from_dict(data)

                return metric_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(Metric | None | Unset, data)

        metric = _parse_metric(d.pop("metric", UNSET))

        def _parse_smart_list(data: object) -> None | SmartList | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                smart_list_type_0 = SmartList.from_dict(data)

                return smart_list_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SmartList | Unset, data)

        smart_list = _parse_smart_list(d.pop("smart_list", UNSET))

        def _parse_big_plan(data: object) -> BigPlan | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                big_plan_type_0 = BigPlan.from_dict(data)

                return big_plan_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(BigPlan | None | Unset, data)

        big_plan = _parse_big_plan(d.pop("big_plan", UNSET))

        def _parse_habit(data: object) -> Habit | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                habit_type_0 = Habit.from_dict(data)

                return habit_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(Habit | None | Unset, data)

        habit = _parse_habit(d.pop("habit", UNSET))

        def _parse_chore(data: object) -> Chore | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                chore_type_0 = Chore.from_dict(data)

                return chore_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(Chore | None | Unset, data)

        chore = _parse_chore(d.pop("chore", UNSET))

        def _parse_progress(data: object) -> InitiativeMeasureProgress | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                progress_type_0 = InitiativeMeasureProgress.from_dict(data)

                return progress_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(InitiativeMeasureProgress | None | Unset, data)

        progress = _parse_progress(d.pop("progress", UNSET))

        initiative_measure_entry = cls(
            measure=measure,
            metric=metric,
            smart_list=smart_list,
            big_plan=big_plan,
            habit=habit,
            chore=chore,
            progress=progress,
        )

        initiative_measure_entry.additional_properties = d
        return initiative_measure_entry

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
