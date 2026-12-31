from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.sent_message_attachment import SentMessageAttachment


T = TypeVar("T", bound="SentMessage")


@_attrs_define
class SentMessage:
    """What the no-op email sender was asked to send, for the tests to read back.

    Attributes:
        email_address (str): An email address.
        subject (str):
        html_body (str):
        attachments (list[SentMessageAttachment]):
    """

    email_address: str
    subject: str
    html_body: str
    attachments: list[SentMessageAttachment]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        email_address = self.email_address

        subject = self.subject

        html_body = self.html_body

        attachments = []
        for attachments_item_data in self.attachments:
            attachments_item = attachments_item_data.to_dict()
            attachments.append(attachments_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "email_address": email_address,
                "subject": subject,
                "html_body": html_body,
                "attachments": attachments,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.sent_message_attachment import SentMessageAttachment  # noqa: PLC0415

        d = dict(src_dict)
        email_address = d.pop("email_address")

        subject = d.pop("subject")

        html_body = d.pop("html_body")

        attachments = []
        _attachments = d.pop("attachments")
        for attachments_item_data in _attachments:
            attachments_item = SentMessageAttachment.from_dict(attachments_item_data)

            attachments.append(attachments_item)

        sent_message = cls(
            email_address=email_address,
            subject=subject,
            html_body=html_body,
            attachments=attachments,
        )

        sent_message.additional_properties = d
        return sent_message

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
