"""Loading what the outcomes and efforts of initiatives are of."""

from typing import Final

from jupiter.core.apps.big_plans.root import BigPlan
from jupiter.core.apps.chores.root import Chore
from jupiter.core.apps.habits.sub.habit.root import Habit
from jupiter.core.apps.initiatives.sub.measure.root import InitiativeMeasure
from jupiter.core.apps.metrics.root import Metric
from jupiter.core.apps.smart_lists.root import SmartList
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import AccessStatusRepository
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.storage.repository import DomainUnitOfWork

InitiativeSubject = Metric | SmartList | BigPlan | Habit | Chore

INITIATIVE_SUBJECT_TYPES: Final[dict[str, type[InitiativeSubject]]] = {
    NamedEntityTag.METRIC.value: Metric,
    NamedEntityTag.SMART_LIST.value: SmartList,
    NamedEntityTag.BIG_PLAN.value: BigPlan,
    NamedEntityTag.HABIT.value: Habit,
    NamedEntityTag.CHORE.value: Chore,
}


class LoadInitiativeSubjectsService:
    """Load what some measures are of, as far as a user can see it.

    Archived ones too, as a measure keeps its history. It makes a query for each
    kind, whatever the number of measures.
    """

    async def do_it(
        self,
        uow: DomainUnitOfWork,
        user_ref_id: EntityId,
        measures: list[InitiativeMeasure],
    ) -> dict[EntityLink, InitiativeSubject]:
        """Load the subjects by the links the measures have to them."""
        links = list({measure.subject for measure in measures})
        if not links:
            return {}
        statuses = await uow.get(AccessStatusRepository).load_all_for_entities_and_user(
            links, user_ref_id
        )
        readable = {
            status.entity
            for status in statuses
            if status.access_level.allows(AccessLevel.READER)
        }

        subjects: dict[EntityLink, InitiativeSubject] = {}
        for the_type, entity_type in INITIATIVE_SUBJECT_TYPES.items():
            ref_ids = [link.ref_id for link in readable if link.the_type == the_type]
            if not ref_ids:
                continue
            for subject in await uow.get_for(entity_type).find_all_generic(
                allow_archived=True, ref_id=ref_ids
            ):
                subjects[EntityLink.std(the_type, subject.ref_id)] = subject
        return subjects
