"""The command for finding initiatives."""

from jupiter.core.apps.initiatives.root import Initiative
from jupiter.core.apps.initiatives.status import InitiativeStatus
from jupiter.core.apps.initiatives.sub.measure.measure_entry import (
    InitiativeMeasureEntry,
)
from jupiter.core.apps.initiatives.sub.measure.root import InitiativeMeasure
from jupiter.core.apps.initiatives.sub.measure.service.progress import (
    InitiativeProgressService,
)
from jupiter.core.apps.life_plan.sub.aspects.root import Aspect
from jupiter.core.apps.life_plan.sub.chapters.root import Chapter
from jupiter.core.apps.life_plan.sub.goals.root import Goal
from jupiter.core.common.sub.access.sub.status.root import (
    AccessStatus,
    AccessStatusRepository,
)
from jupiter.core.common.sub.access.sub.status.service.owner_user_ref_ids_for_entities import (
    OwnerUserRefIdsForEntitiesService,
)
from jupiter.core.common.sub.contacts.sub.contact.root import Contact
from jupiter.core.common.sub.contacts.sub.link.root import ContactLink
from jupiter.core.common.sub.locations.sub.link.root import LocationLink
from jupiter.core.common.sub.locations.sub.location.root import Location
from jupiter.core.common.sub.notes.root import Note
from jupiter.core.common.sub.tags.sub.link.service.load_tags_of import load_tags_of
from jupiter.core.common.sub.tags.sub.tag.root import Tag
from jupiter.core.config import JupiterLoggedInReadonlyContext
from jupiter.core.crown_entity_support import (
    JupiterFindCrownEntityArgs,
    JupiterFindCrownEntityUseCase,
)
from jupiter.core.features import WorkspaceFeature
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.users.root import UserRepository
from jupiter.core.users.user_light import UserLight
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.use_case import UnavailableForContextError, readonly_use_case
from jupiter.framework.use_case_io import (
    UseCaseResultBase,
    use_case_args,
    use_case_result,
    use_case_result_part,
)


@use_case_args
class InitiativeFindArgs(JupiterFindCrownEntityArgs):
    """Initiative find args."""

    allow_archived: bool | None
    include_tags: bool | None
    include_life_plan: bool | None
    include_notes: bool | None
    include_measures: bool | None
    filter_ref_ids: list[EntityId] | None
    filter_statuses: list[InitiativeStatus] | None
    filter_aspect_ref_ids: list[EntityId] | None
    filter_chapter_ref_ids: list[EntityId] | None
    filter_goal_ref_ids: list[EntityId] | None
    filter_tag_ref_ids: list[EntityId] | None


@use_case_result_part
class InitiativeFindResultEntry(UseCaseResultBase):
    """A single initiative, with what was asked for about it."""

    initiative: Initiative
    measures: list[InitiativeMeasureEntry] | None
    note: Note | None
    aspect: Aspect | None
    chapter: Chapter | None
    goal: Goal | None
    tags: list[Tag]
    contacts: list[Contact]
    location: Location | None
    owner: UserLight
    access_status: AccessStatus


@use_case_result
class InitiativeFindResult(UseCaseResultBase):
    """Initiative find result."""

    entries: list[InitiativeFindResultEntry]


@readonly_use_case(WorkspaceFeature.INITIATIVES)
class InitiativeFindUseCase(
    JupiterFindCrownEntityUseCase[InitiativeFindArgs, InitiativeFindResult]
):
    """The command for finding initiatives.

    The filters narrow each other down. Within one, any of its values will do.
    """

    async def _perform_transactional_read(
        self,
        uow: DomainUnitOfWork,
        context: JupiterLoggedInReadonlyContext,
        args: InitiativeFindArgs,
    ) -> InitiativeFindResult:
        """Execute the command's action."""
        allow_archived = args.allow_archived or False

        if not context.workspace.is_feature_available(WorkspaceFeature.LIFE_PLAN) and (
            args.filter_aspect_ref_ids is not None
            or args.filter_chapter_ref_ids is not None
            or args.filter_goal_ref_ids is not None
        ):
            raise UnavailableForContextError(WorkspaceFeature.LIFE_PLAN)

        initiatives = [
            it
            for it in await self.find_all_entities(
                uow,
                context.user.ref_id,
                Initiative,
                allow_archived=allow_archived,
                filter_ref_ids=args.filter_ref_ids,
            )
            if (args.filter_statuses is None or it.status in args.filter_statuses)
            and (
                args.filter_aspect_ref_ids is None
                or it.aspect_ref_id in args.filter_aspect_ref_ids
            )
            and (
                args.filter_chapter_ref_ids is None
                or it.chapter_ref_id in args.filter_chapter_ref_ids
            )
            and (
                args.filter_goal_ref_ids is None
                or it.goal_ref_id in args.filter_goal_ref_ids
            )
        ]
        if not initiatives:
            return InitiativeFindResult(entries=[])

        tag_links_by_ref_id, tags_by_ref_id = (
            await load_tags_of(uow, _links_to(initiatives))
            if args.include_tags or args.filter_tag_ref_ids is not None
            else ({}, {})
        )
        if args.filter_tag_ref_ids is not None:
            tagged_ref_ids = {
                owner_ref_id
                for owner_ref_id, tag_link in tag_links_by_ref_id.items()
                if not set(args.filter_tag_ref_ids).isdisjoint(tag_link.ref_ids)
            }
            initiatives = [it for it in initiatives if it.ref_id in tagged_ref_ids]
            if not initiatives:
                return InitiativeFindResult(entries=[])

        links = _links_to(initiatives)

        aspects_by_ref_id: dict[EntityId | None, Aspect] = {}
        chapters_by_ref_id: dict[EntityId | None, Chapter] = {}
        goals_by_ref_id: dict[EntityId | None, Goal] = {}
        if args.include_life_plan:
            aspects_by_ref_id = {
                it.ref_id: it
                for it in await uow.get_for(Aspect).find_all_generic(
                    allow_archived=allow_archived,
                    ref_id=list({it.aspect_ref_id for it in initiatives}),
                )
            }
            chapter_ref_ids = {
                it.chapter_ref_id for it in initiatives if it.chapter_ref_id is not None
            }
            if chapter_ref_ids:
                chapters_by_ref_id = {
                    it.ref_id: it
                    for it in await uow.get_for(Chapter).find_all_generic(
                        allow_archived=allow_archived, ref_id=list(chapter_ref_ids)
                    )
                }
            goal_ref_ids = {
                it.goal_ref_id for it in initiatives if it.goal_ref_id is not None
            }
            if goal_ref_ids:
                goals_by_ref_id = {
                    it.ref_id: it
                    for it in await uow.get_for(Goal).find_all_generic(
                        allow_archived=allow_archived, ref_id=list(goal_ref_ids)
                    )
                }

        notes_by_ref_id: dict[EntityId, Note] = {}
        if args.include_notes:
            notes_by_ref_id = {
                it.owner.ref_id: it
                for it in await uow.get_for(Note).find_all_generic(
                    allow_archived=allow_archived, owner=links
                )
            }

        measures_by_ref_id: dict[EntityId, list[InitiativeMeasureEntry]] = {}
        if args.include_measures:
            measures_by_ref_id = await InitiativeProgressService().do_it(
                uow,
                context.user,
                self._time_provider.get_current_time(),
                initiatives,
                await uow.get_for(InitiativeMeasure).find_all_generic(
                    allow_archived=allow_archived,
                    initiative_ref_id=[it.ref_id for it in initiatives],
                ),
            )

        contact_ref_ids_by_ref_id = {
            it.owner.ref_id: it.contacts_ref_ids
            for it in await uow.get_for(ContactLink).find_all_generic(
                allow_archived=False, owner=links
            )
        }
        all_contact_ref_ids = {
            ref_id
            for contact_ref_ids in contact_ref_ids_by_ref_id.values()
            for ref_id in contact_ref_ids
        }
        contacts_by_ref_id: dict[EntityId, Contact] = {}
        if all_contact_ref_ids:
            contacts_by_ref_id = {
                it.ref_id: it
                for it in await uow.get_for(Contact).find_all_generic(
                    allow_archived=False, ref_id=list(all_contact_ref_ids)
                )
            }

        location_ref_id_by_ref_id = {
            it.owner.ref_id: it.locations_ref_ids[0]
            for it in await uow.get_for(LocationLink).find_all_generic(
                allow_archived=False, owner=links
            )
            if it.locations_ref_ids
        }
        locations_by_ref_id: dict[EntityId | None, Location] = {}
        if location_ref_id_by_ref_id:
            locations_by_ref_id = {
                it.ref_id: it
                for it in await uow.get_for(Location).find_all_generic(
                    allow_archived=False,
                    ref_id=list(set(location_ref_id_by_ref_id.values())),
                )
            }

        owner_ref_ids_by_ref_id = await OwnerUserRefIdsForEntitiesService().do_it(
            uow, links
        )
        owners_by_ref_id = {
            it.ref_id: it
            for it in await uow.get(UserRepository).find_all_light_by_ref_ids(
                list(set(owner_ref_ids_by_ref_id.values()))
            )
        }
        access_statuses_by_ref_id = {
            it.entity.ref_id: it
            for it in await uow.get(
                AccessStatusRepository
            ).load_all_for_entities_and_user(links, context.user.ref_id)
        }

        return InitiativeFindResult(
            entries=[
                InitiativeFindResultEntry(
                    initiative=it,
                    measures=measures_by_ref_id.get(it.ref_id),
                    note=notes_by_ref_id.get(it.ref_id),
                    aspect=aspects_by_ref_id.get(it.aspect_ref_id),
                    chapter=chapters_by_ref_id.get(it.chapter_ref_id),
                    goal=goals_by_ref_id.get(it.goal_ref_id),
                    tags=(
                        [
                            tags_by_ref_id[tag_ref_id]
                            for tag_ref_id in tag_links_by_ref_id[it.ref_id].ref_ids
                            if tag_ref_id in tags_by_ref_id
                        ]
                        if args.include_tags and it.ref_id in tag_links_by_ref_id
                        else []
                    ),
                    contacts=[
                        contacts_by_ref_id[contact_ref_id]
                        for contact_ref_id in contact_ref_ids_by_ref_id.get(
                            it.ref_id, []
                        )
                        if contact_ref_id in contacts_by_ref_id
                    ],
                    location=locations_by_ref_id.get(
                        location_ref_id_by_ref_id.get(it.ref_id)
                    ),
                    owner=owners_by_ref_id[owner_ref_ids_by_ref_id[it.ref_id]],
                    access_status=access_statuses_by_ref_id[it.ref_id],
                )
                for it in initiatives
            ]
        )


def _links_to(initiatives: list[Initiative]) -> list[EntityLink]:
    return [
        EntityLink.std(NamedEntityTag.INITIATIVE.value, it.ref_id) for it in initiatives
    ]
