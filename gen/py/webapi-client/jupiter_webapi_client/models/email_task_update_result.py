from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.email_task import EmailTask
    from ..models.inbox_task import InboxTask


T = TypeVar("T", bound="EmailTaskUpdateResult")


@_attrs_define
class EmailTaskUpdateResult:
    """EmailTaskUpdate result.

    Attributes:
        updated_email_task (EmailTask): An email task which needs to be converted into an inbox task.
        updated_inbox_task (InboxTask | None | Unset):
    """

    updated_email_task: EmailTask
    updated_inbox_task: InboxTask | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.inbox_task import InboxTask  # noqa: PLC0415

        updated_email_task = self.updated_email_task.to_dict()

        updated_inbox_task: dict[str, Any] | None | Unset
        if isinstance(self.updated_inbox_task, Unset):
            updated_inbox_task = UNSET
        elif isinstance(self.updated_inbox_task, InboxTask):
            updated_inbox_task = self.updated_inbox_task.to_dict()
        else:
            updated_inbox_task = self.updated_inbox_task

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "updated_email_task": updated_email_task,
            }
        )
        if updated_inbox_task is not UNSET:
            field_dict["updated_inbox_task"] = updated_inbox_task

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_task import EmailTask  # noqa: PLC0415
        from ..models.inbox_task import InboxTask  # noqa: PLC0415

        d = dict(src_dict)
        updated_email_task = EmailTask.from_dict(d.pop("updated_email_task"))

        def _parse_updated_inbox_task(data: object) -> InboxTask | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                updated_inbox_task_type_0 = InboxTask.from_dict(data)

                return updated_inbox_task_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(InboxTask | None | Unset, data)

        updated_inbox_task = _parse_updated_inbox_task(d.pop("updated_inbox_task", UNSET))

        email_task_update_result = cls(
            updated_email_task=updated_email_task,
            updated_inbox_task=updated_inbox_task,
        )

        email_task_update_result.additional_properties = d
        return email_task_update_result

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
