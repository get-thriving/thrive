from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.access_state import AccessState
from ..models.license_channel import LicenseChannel
from ..models.license_holder_kind import LicenseHolderKind
from ..models.license_source import LicenseSource
from ..models.license_status import LicenseStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="LicenseSummary")


@_attrs_define
class LicenseSummary:
    """What an admin sees about a license, with where it is in its life.

    The token is left out: nobody needs to see it, and it is not to be handed
    around.

        Attributes:
            ref_id (str): A generic entity id.
            jti (str): The unique id of a license. It is the `jti` claim of its token.
            holder_kind (LicenseHolderKind): Who a license is held by.
            channel (LicenseChannel): Which way a license was sold.
            source (LicenseSource): How a license got into a deployment.
            status (LicenseStatus): What was decided about an installed license.

                Only decisions are stored. Whether an active license is current, in grace or
                expired is worked out from its dates when it is read.
            seats (int): How many users a license covers. A hosted license has one.
            starts_at (str): A timestamp in the application.
            ends_at (str): A timestamp in the application.
            grace_days (int): The days a license keeps working after its end, while a renewal is sorted.
            grace_ends_at (str): A timestamp in the application.
            installed_time (str): A timestamp in the application.
            state (AccessState | None | Unset):
            licensee_name (None | str | Unset):
            licensee_email (None | str | Unset):
    """

    ref_id: str
    jti: str
    holder_kind: LicenseHolderKind
    channel: LicenseChannel
    source: LicenseSource
    status: LicenseStatus
    seats: int
    starts_at: str
    ends_at: str
    grace_days: int
    grace_ends_at: str
    installed_time: str
    state: AccessState | None | Unset = UNSET
    licensee_name: None | str | Unset = UNSET
    licensee_email: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ref_id = self.ref_id

        jti = self.jti

        holder_kind = self.holder_kind.value

        channel = self.channel.value

        source = self.source.value

        status = self.status.value

        seats = self.seats

        starts_at = self.starts_at

        ends_at = self.ends_at

        grace_days = self.grace_days

        grace_ends_at = self.grace_ends_at

        installed_time = self.installed_time

        state: None | str | Unset
        if isinstance(self.state, Unset):
            state = UNSET
        elif isinstance(self.state, AccessState):
            state = self.state.value
        else:
            state = self.state

        licensee_name: None | str | Unset
        if isinstance(self.licensee_name, Unset):
            licensee_name = UNSET
        else:
            licensee_name = self.licensee_name

        licensee_email: None | str | Unset
        if isinstance(self.licensee_email, Unset):
            licensee_email = UNSET
        else:
            licensee_email = self.licensee_email

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ref_id": ref_id,
                "jti": jti,
                "holder_kind": holder_kind,
                "channel": channel,
                "source": source,
                "status": status,
                "seats": seats,
                "starts_at": starts_at,
                "ends_at": ends_at,
                "grace_days": grace_days,
                "grace_ends_at": grace_ends_at,
                "installed_time": installed_time,
            }
        )
        if state is not UNSET:
            field_dict["state"] = state
        if licensee_name is not UNSET:
            field_dict["licensee_name"] = licensee_name
        if licensee_email is not UNSET:
            field_dict["licensee_email"] = licensee_email

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        ref_id = d.pop("ref_id")

        jti = d.pop("jti")

        holder_kind = LicenseHolderKind(d.pop("holder_kind"))

        channel = LicenseChannel(d.pop("channel"))

        source = LicenseSource(d.pop("source"))

        status = LicenseStatus(d.pop("status"))

        seats = d.pop("seats")

        starts_at = d.pop("starts_at")

        ends_at = d.pop("ends_at")

        grace_days = d.pop("grace_days")

        grace_ends_at = d.pop("grace_ends_at")

        installed_time = d.pop("installed_time")

        def _parse_state(data: object) -> AccessState | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                state_type_0 = AccessState(data)

                return state_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AccessState | None | Unset, data)

        state = _parse_state(d.pop("state", UNSET))

        def _parse_licensee_name(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        licensee_name = _parse_licensee_name(d.pop("licensee_name", UNSET))

        def _parse_licensee_email(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        licensee_email = _parse_licensee_email(d.pop("licensee_email", UNSET))

        license_summary = cls(
            ref_id=ref_id,
            jti=jti,
            holder_kind=holder_kind,
            channel=channel,
            source=source,
            status=status,
            seats=seats,
            starts_at=starts_at,
            ends_at=ends_at,
            grace_days=grace_days,
            grace_ends_at=grace_ends_at,
            installed_time=installed_time,
            state=state,
            licensee_name=licensee_name,
            licensee_email=licensee_email,
        )

        license_summary.additional_properties = d
        return license_summary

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
