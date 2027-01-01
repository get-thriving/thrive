from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.access_status import AccessStatus
    from ..models.aspect import Aspect
    from ..models.chapter import Chapter
    from ..models.contact import Contact
    from ..models.goal import Goal
    from ..models.initiative import Initiative
    from ..models.initiative_measure_entry import InitiativeMeasureEntry
    from ..models.location import Location
    from ..models.note import Note
    from ..models.tag import Tag
    from ..models.user_light import UserLight


T = TypeVar("T", bound="InitiativeFindResultEntry")


@_attrs_define
class InitiativeFindResultEntry:
    """A single initiative, with what was asked for about it.

    Attributes:
        initiative (Initiative): A plan bigger than a big plan, and more concrete than a goal of the life plan.
        tags (list[Tag]):
        contacts (list[Contact]):
        owner (UserLight): A user's ref id, name, and email address.
        access_status (AccessStatus): The effective access status of a principal over a resource.
        measures (list[InitiativeMeasureEntry] | None | Unset):
        note (None | Note | Unset):
        aspect (Aspect | None | Unset):
        chapter (Chapter | None | Unset):
        goal (Goal | None | Unset):
        location (Location | None | Unset):
    """

    initiative: Initiative
    tags: list[Tag]
    contacts: list[Contact]
    owner: UserLight
    access_status: AccessStatus
    measures: list[InitiativeMeasureEntry] | None | Unset = UNSET
    note: None | Note | Unset = UNSET
    aspect: Aspect | None | Unset = UNSET
    chapter: Chapter | None | Unset = UNSET
    goal: Goal | None | Unset = UNSET
    location: Location | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.aspect import Aspect  # noqa: PLC0415
        from ..models.chapter import Chapter  # noqa: PLC0415
        from ..models.goal import Goal  # noqa: PLC0415
        from ..models.location import Location  # noqa: PLC0415
        from ..models.note import Note  # noqa: PLC0415

        initiative = self.initiative.to_dict()

        tags = []
        for tags_item_data in self.tags:
            tags_item = tags_item_data.to_dict()
            tags.append(tags_item)

        contacts = []
        for contacts_item_data in self.contacts:
            contacts_item = contacts_item_data.to_dict()
            contacts.append(contacts_item)

        owner = self.owner.to_dict()

        access_status = self.access_status.to_dict()

        measures: list[dict[str, Any]] | None | Unset
        if isinstance(self.measures, Unset):
            measures = UNSET
        elif isinstance(self.measures, list):
            measures = []
            for measures_type_0_item_data in self.measures:
                measures_type_0_item = measures_type_0_item_data.to_dict()
                measures.append(measures_type_0_item)

        else:
            measures = self.measures

        note: dict[str, Any] | None | Unset
        if isinstance(self.note, Unset):
            note = UNSET
        elif isinstance(self.note, Note):
            note = self.note.to_dict()
        else:
            note = self.note

        aspect: dict[str, Any] | None | Unset
        if isinstance(self.aspect, Unset):
            aspect = UNSET
        elif isinstance(self.aspect, Aspect):
            aspect = self.aspect.to_dict()
        else:
            aspect = self.aspect

        chapter: dict[str, Any] | None | Unset
        if isinstance(self.chapter, Unset):
            chapter = UNSET
        elif isinstance(self.chapter, Chapter):
            chapter = self.chapter.to_dict()
        else:
            chapter = self.chapter

        goal: dict[str, Any] | None | Unset
        if isinstance(self.goal, Unset):
            goal = UNSET
        elif isinstance(self.goal, Goal):
            goal = self.goal.to_dict()
        else:
            goal = self.goal

        location: dict[str, Any] | None | Unset
        if isinstance(self.location, Unset):
            location = UNSET
        elif isinstance(self.location, Location):
            location = self.location.to_dict()
        else:
            location = self.location

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "initiative": initiative,
                "tags": tags,
                "contacts": contacts,
                "owner": owner,
                "access_status": access_status,
            }
        )
        if measures is not UNSET:
            field_dict["measures"] = measures
        if note is not UNSET:
            field_dict["note"] = note
        if aspect is not UNSET:
            field_dict["aspect"] = aspect
        if chapter is not UNSET:
            field_dict["chapter"] = chapter
        if goal is not UNSET:
            field_dict["goal"] = goal
        if location is not UNSET:
            field_dict["location"] = location

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.access_status import AccessStatus  # noqa: PLC0415
        from ..models.aspect import Aspect  # noqa: PLC0415
        from ..models.chapter import Chapter  # noqa: PLC0415
        from ..models.contact import Contact  # noqa: PLC0415
        from ..models.goal import Goal  # noqa: PLC0415
        from ..models.initiative import Initiative  # noqa: PLC0415
        from ..models.initiative_measure_entry import InitiativeMeasureEntry  # noqa: PLC0415
        from ..models.location import Location  # noqa: PLC0415
        from ..models.note import Note  # noqa: PLC0415
        from ..models.tag import Tag  # noqa: PLC0415
        from ..models.user_light import UserLight  # noqa: PLC0415

        d = dict(src_dict)
        initiative = Initiative.from_dict(d.pop("initiative"))

        tags = []
        _tags = d.pop("tags")
        for tags_item_data in _tags:
            tags_item = Tag.from_dict(tags_item_data)

            tags.append(tags_item)

        contacts = []
        _contacts = d.pop("contacts")
        for contacts_item_data in _contacts:
            contacts_item = Contact.from_dict(contacts_item_data)

            contacts.append(contacts_item)

        owner = UserLight.from_dict(d.pop("owner"))

        access_status = AccessStatus.from_dict(d.pop("access_status"))

        def _parse_measures(data: object) -> list[InitiativeMeasureEntry] | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, list):
                    raise TypeError()
                measures_type_0 = []
                _measures_type_0 = data
                for measures_type_0_item_data in _measures_type_0:
                    measures_type_0_item = InitiativeMeasureEntry.from_dict(measures_type_0_item_data)

                    measures_type_0.append(measures_type_0_item)

                return measures_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(list[InitiativeMeasureEntry] | None | Unset, data)

        measures = _parse_measures(d.pop("measures", UNSET))

        def _parse_note(data: object) -> None | Note | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                note_type_0 = Note.from_dict(data)

                return note_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Note | Unset, data)

        note = _parse_note(d.pop("note", UNSET))

        def _parse_aspect(data: object) -> Aspect | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                aspect_type_0 = Aspect.from_dict(data)

                return aspect_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(Aspect | None | Unset, data)

        aspect = _parse_aspect(d.pop("aspect", UNSET))

        def _parse_chapter(data: object) -> Chapter | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                chapter_type_0 = Chapter.from_dict(data)

                return chapter_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(Chapter | None | Unset, data)

        chapter = _parse_chapter(d.pop("chapter", UNSET))

        def _parse_goal(data: object) -> Goal | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                goal_type_0 = Goal.from_dict(data)

                return goal_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(Goal | None | Unset, data)

        goal = _parse_goal(d.pop("goal", UNSET))

        def _parse_location(data: object) -> Location | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                location_type_0 = Location.from_dict(data)

                return location_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(Location | None | Unset, data)

        location = _parse_location(d.pop("location", UNSET))

        initiative_find_result_entry = cls(
            initiative=initiative,
            tags=tags,
            contacts=contacts,
            owner=owner,
            access_status=access_status,
            measures=measures,
            note=note,
            aspect=aspect,
            chapter=chapter,
            goal=goal,
            location=location,
        )

        initiative_find_result_entry.additional_properties = d
        return initiative_find_result_entry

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
