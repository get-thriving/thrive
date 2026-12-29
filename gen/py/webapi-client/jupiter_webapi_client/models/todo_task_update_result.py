from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.inbox_task import InboxTask
    from ..models.record_score_result import RecordScoreResult
    from ..models.record_streak_result import RecordStreakResult
    from ..models.todo_task import TodoTask


T = TypeVar("T", bound="TodoTaskUpdateResult")


@_attrs_define
class TodoTaskUpdateResult:
    """TodoTaskUpdate result.

    Attributes:
        updated_todo_task (TodoTask): A todo task.
        updated_inbox_task (InboxTask): An inbox task.
        record_score_result (None | RecordScoreResult | Unset):
        record_streak_result (None | RecordStreakResult | Unset):
    """

    updated_todo_task: TodoTask
    updated_inbox_task: InboxTask
    record_score_result: None | RecordScoreResult | Unset = UNSET
    record_streak_result: None | RecordStreakResult | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.record_score_result import RecordScoreResult  # noqa: PLC0415
        from ..models.record_streak_result import RecordStreakResult  # noqa: PLC0415

        updated_todo_task = self.updated_todo_task.to_dict()

        updated_inbox_task = self.updated_inbox_task.to_dict()

        record_score_result: dict[str, Any] | None | Unset
        if isinstance(self.record_score_result, Unset):
            record_score_result = UNSET
        elif isinstance(self.record_score_result, RecordScoreResult):
            record_score_result = self.record_score_result.to_dict()
        else:
            record_score_result = self.record_score_result

        record_streak_result: dict[str, Any] | None | Unset
        if isinstance(self.record_streak_result, Unset):
            record_streak_result = UNSET
        elif isinstance(self.record_streak_result, RecordStreakResult):
            record_streak_result = self.record_streak_result.to_dict()
        else:
            record_streak_result = self.record_streak_result

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "updated_todo_task": updated_todo_task,
                "updated_inbox_task": updated_inbox_task,
            }
        )
        if record_score_result is not UNSET:
            field_dict["record_score_result"] = record_score_result
        if record_streak_result is not UNSET:
            field_dict["record_streak_result"] = record_streak_result

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.inbox_task import InboxTask  # noqa: PLC0415
        from ..models.record_score_result import RecordScoreResult  # noqa: PLC0415
        from ..models.record_streak_result import RecordStreakResult  # noqa: PLC0415
        from ..models.todo_task import TodoTask  # noqa: PLC0415

        d = dict(src_dict)
        updated_todo_task = TodoTask.from_dict(d.pop("updated_todo_task"))

        updated_inbox_task = InboxTask.from_dict(d.pop("updated_inbox_task"))

        def _parse_record_score_result(data: object) -> None | RecordScoreResult | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                record_score_result_type_0 = RecordScoreResult.from_dict(data)

                return record_score_result_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | RecordScoreResult | Unset, data)

        record_score_result = _parse_record_score_result(d.pop("record_score_result", UNSET))

        def _parse_record_streak_result(data: object) -> None | RecordStreakResult | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                record_streak_result_type_0 = RecordStreakResult.from_dict(data)

                return record_streak_result_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | RecordStreakResult | Unset, data)

        record_streak_result = _parse_record_streak_result(d.pop("record_streak_result", UNSET))

        todo_task_update_result = cls(
            updated_todo_task=updated_todo_task,
            updated_inbox_task=updated_inbox_task,
            record_score_result=record_score_result,
            record_streak_result=record_streak_result,
        )

        todo_task_update_result.additional_properties = d
        return todo_task_update_result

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
