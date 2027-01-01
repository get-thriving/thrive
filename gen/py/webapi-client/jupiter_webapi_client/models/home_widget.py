from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.widget_type import WidgetType
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.empty_home_widget_properties import EmptyHomeWidgetProperties
    from ..models.initiative_home_widget_properties import InitiativeHomeWidgetProperties
    from ..models.key_big_plans_progress_home_widget_properties import KeyBigPlansProgressHomeWidgetProperties
    from ..models.key_habits_streaks_home_widget_properties import KeyHabitsStreaksHomeWidgetProperties
    from ..models.widget_geometry import WidgetGeometry


T = TypeVar("T", bound="HomeWidget")


@_attrs_define
class HomeWidget:
    """A widget on the home page.

    Attributes:
        ref_id (str): A generic entity id.
        version (int):
        archived (bool):
        created_time (str): A timestamp in the application.
        last_modified_time (str): A timestamp in the application.
        name (str): The name for an entity which acts as both name and unique identifier.
        home_tab_ref_id (str):
        the_type (WidgetType): A type of widget.
        geometry (WidgetGeometry): A geometry of a widget.
        properties (EmptyHomeWidgetProperties | InitiativeHomeWidgetProperties | KeyBigPlansProgressHomeWidgetProperties
            | KeyHabitsStreaksHomeWidgetProperties):
        archival_reason (None | str | Unset):
        archived_time (None | str | Unset):
    """

    ref_id: str
    version: int
    archived: bool
    created_time: str
    last_modified_time: str
    name: str
    home_tab_ref_id: str
    the_type: WidgetType
    geometry: WidgetGeometry
    properties: (
        EmptyHomeWidgetProperties
        | InitiativeHomeWidgetProperties
        | KeyBigPlansProgressHomeWidgetProperties
        | KeyHabitsStreaksHomeWidgetProperties
    )
    archival_reason: None | str | Unset = UNSET
    archived_time: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.initiative_home_widget_properties import InitiativeHomeWidgetProperties  # noqa: PLC0415
        from ..models.key_big_plans_progress_home_widget_properties import KeyBigPlansProgressHomeWidgetProperties  # noqa: PLC0415
        from ..models.key_habits_streaks_home_widget_properties import KeyHabitsStreaksHomeWidgetProperties  # noqa: PLC0415

        ref_id = self.ref_id

        version = self.version

        archived = self.archived

        created_time = self.created_time

        last_modified_time = self.last_modified_time

        name = self.name

        home_tab_ref_id = self.home_tab_ref_id

        the_type = self.the_type.value

        geometry = self.geometry.to_dict()

        properties: dict[str, Any]
        if isinstance(self.properties, KeyHabitsStreaksHomeWidgetProperties):
            properties = self.properties.to_dict()
        elif isinstance(self.properties, KeyBigPlansProgressHomeWidgetProperties):
            properties = self.properties.to_dict()
        elif isinstance(self.properties, InitiativeHomeWidgetProperties):
            properties = self.properties.to_dict()
        else:
            properties = self.properties.to_dict()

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
                "home_tab_ref_id": home_tab_ref_id,
                "the_type": the_type,
                "geometry": geometry,
                "properties": properties,
            }
        )
        if archival_reason is not UNSET:
            field_dict["archival_reason"] = archival_reason
        if archived_time is not UNSET:
            field_dict["archived_time"] = archived_time

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.empty_home_widget_properties import EmptyHomeWidgetProperties  # noqa: PLC0415
        from ..models.initiative_home_widget_properties import InitiativeHomeWidgetProperties  # noqa: PLC0415
        from ..models.key_big_plans_progress_home_widget_properties import KeyBigPlansProgressHomeWidgetProperties  # noqa: PLC0415
        from ..models.key_habits_streaks_home_widget_properties import KeyHabitsStreaksHomeWidgetProperties  # noqa: PLC0415
        from ..models.widget_geometry import WidgetGeometry  # noqa: PLC0415

        d = dict(src_dict)
        ref_id = d.pop("ref_id")

        version = d.pop("version")

        archived = d.pop("archived")

        created_time = d.pop("created_time")

        last_modified_time = d.pop("last_modified_time")

        name = d.pop("name")

        home_tab_ref_id = d.pop("home_tab_ref_id")

        the_type = WidgetType(d.pop("the_type"))

        geometry = WidgetGeometry.from_dict(d.pop("geometry"))

        def _parse_properties(
            data: object,
        ) -> (
            EmptyHomeWidgetProperties
            | InitiativeHomeWidgetProperties
            | KeyBigPlansProgressHomeWidgetProperties
            | KeyHabitsStreaksHomeWidgetProperties
        ):
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                properties_type_0 = KeyHabitsStreaksHomeWidgetProperties.from_dict(data)

                return properties_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                properties_type_1 = KeyBigPlansProgressHomeWidgetProperties.from_dict(data)

                return properties_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                properties_type_2 = InitiativeHomeWidgetProperties.from_dict(data)

                return properties_type_2
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            if not isinstance(data, dict):
                raise TypeError()
            properties_type_3 = EmptyHomeWidgetProperties.from_dict(data)

            return properties_type_3

        properties = _parse_properties(d.pop("properties"))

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

        home_widget = cls(
            ref_id=ref_id,
            version=version,
            archived=archived,
            created_time=created_time,
            last_modified_time=last_modified_time,
            name=name,
            home_tab_ref_id=home_tab_ref_id,
            the_type=the_type,
            geometry=geometry,
            properties=properties,
            archival_reason=archival_reason,
            archived_time=archived_time,
        )

        home_widget.additional_properties = d
        return home_widget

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
