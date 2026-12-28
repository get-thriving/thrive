from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.recurring_task_gen_params import RecurringTaskGenParams


T = TypeVar("T", bound="PersonSyncedState")


@_attrs_define
class PersonSyncedState:
    """The fields of a person that its tasks are made from, as last synced.

    Its name, which is its contact's and is on its catch up tasks and those of
    its occasions, and its catch up params, whose absence means it has no
    catch up tasks. Its scheduling params are not copied onto the tasks, so a
    change to them leaves the person in sync.

        Attributes:
            name (str): The name of a contact.
            synced_time (str): A timestamp in the application.
            catch_up_params (None | RecurringTaskGenParams | Unset):
    """

    name: str
    synced_time: str
    catch_up_params: None | RecurringTaskGenParams | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.recurring_task_gen_params import RecurringTaskGenParams  # noqa: PLC0415

        name = self.name

        synced_time = self.synced_time

        catch_up_params: dict[str, Any] | None | Unset
        if isinstance(self.catch_up_params, Unset):
            catch_up_params = UNSET
        elif isinstance(self.catch_up_params, RecurringTaskGenParams):
            catch_up_params = self.catch_up_params.to_dict()
        else:
            catch_up_params = self.catch_up_params

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "synced_time": synced_time,
            }
        )
        if catch_up_params is not UNSET:
            field_dict["catch_up_params"] = catch_up_params

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.recurring_task_gen_params import RecurringTaskGenParams  # noqa: PLC0415

        d = dict(src_dict)
        name = d.pop("name")

        synced_time = d.pop("synced_time")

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

        person_synced_state = cls(
            name=name,
            synced_time=synced_time,
            catch_up_params=catch_up_params,
        )

        person_synced_state.additional_properties = d
        return person_synced_state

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
