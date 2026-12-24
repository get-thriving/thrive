"""Load a full day block and associated data."""

from jupiter.core.apps.big_plans.root import BigPlan
from jupiter.core.apps.big_plans.sub.milestones.root import BigPlanMilestone
from jupiter.core.apps.prm.sub.person.root import Person
from jupiter.core.apps.prm.sub.person.sub.occasion.root import Occasion
from jupiter.core.apps.schedule.sub.event_full_days.root import (
    ScheduleEventFullDays,
)
from jupiter.core.apps.vacations.sub.vacation.root import Vacation
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.contacts.sub.contact.root import Contact
from jupiter.core.common.sub.contacts.sub.link.root import ContactLinkRepository
from jupiter.core.common.sub.time_events.domain import TimeEventDomain
from jupiter.core.common.sub.time_events.sub.full_days_block.root import (
    ALLOWED_TIME_EVENT_FULL_DAYS_OWNER_TYPES,
    TimeEventFullDaysBlock,
)
from jupiter.core.config import (
    JupiterLoggedInReadonlyContext,
)
from jupiter.core.leaf_support_entity_support import (
    JupiterLoadLeafSupportEntityArgs,
    JupiterLoadLeafSupportEntityUseCase,
)
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.use_case import (
    readonly_use_case,
)
from jupiter.framework.use_case_io import (
    UseCaseResultBase,
    use_case_args,
    use_case_result,
)


@use_case_args
class TimeEventFullDaysBlockLoadArgs(JupiterLoadLeafSupportEntityArgs):
    """FullDaysBlockLoadArgs."""

    ref_id: EntityId
    allow_archived: bool | None


@use_case_result
class TimeEventFullDaysBlockLoadResult(UseCaseResultBase):
    """FullDaysBlockLoadResult."""

    full_days_block: TimeEventFullDaysBlock
    schedule_event: ScheduleEventFullDays | None
    person: Person | None
    contact: Contact | None
    occasion: Occasion | None
    vacation: Vacation | None
    big_plan_milestone: BigPlanMilestone | None
    big_plan: BigPlan | None


@readonly_use_case()
class TimeEventFullDaysBlockLoadUseCase(
    JupiterLoadLeafSupportEntityUseCase[
        TimeEventFullDaysBlockLoadArgs, TimeEventFullDaysBlockLoadResult
    ]
):
    """Load a full day block and associated data."""

    async def _perform_transactional_read(
        self,
        uow: DomainUnitOfWork,
        context: JupiterLoggedInReadonlyContext,
        args: TimeEventFullDaysBlockLoadArgs,
    ) -> TimeEventFullDaysBlockLoadResult:
        """Load a full day block and associated data."""
        allow_archived = args.allow_archived or False
        _, full_days_block = await self.load_for_owner(
            uow,
            TimeEventDomain,
            TimeEventFullDaysBlock,
            args.ref_id,
            context.user.ref_id,
            context.workspace.ref_id,
            ALLOWED_TIME_EVENT_FULL_DAYS_OWNER_TYPES,
            AccessLevel.READER,
            allow_archived=allow_archived,
        )

        schedule_event = None
        if (
            full_days_block.owner.the_type
            == NamedEntityTag.SCHEDULE_EVENT_FULL_DAYS_BLOCK.value
        ):
            schedule_event = await uow.get_for(ScheduleEventFullDays).load_by_id(
                full_days_block.owner.ref_id,
                allow_archived=allow_archived,
            )

        person = None
        contact = None
        occasion = None
        if full_days_block.owner.the_type == NamedEntityTag.OCCASION.value:
            occasion = await uow.get_for(Occasion).load_by_id(
                full_days_block.owner.ref_id,
                allow_archived=allow_archived,
            )
            person = await uow.get_for(Person).load_by_id(
                occasion.person.ref_id,
                allow_archived=allow_archived,
            )
            # A person has its one contact, made with it and kept with it.
            contact_link = await uow.get(ContactLinkRepository).load_optional_for_owner(
                EntityLink.std(NamedEntityTag.PERSON.value, person.ref_id),
            )
            assert contact_link is not None
            [contact_ref_id] = contact_link.contacts_ref_ids
            contact = await uow.get_for(Contact).load_by_id(
                contact_ref_id, allow_archived=True
            )

        vacation = None
        if full_days_block.owner.the_type == NamedEntityTag.VACATION.value:
            vacation = await uow.get_for(Vacation).load_by_id(
                full_days_block.owner.ref_id,
                allow_archived=allow_archived,
            )

        big_plan_milestone = None
        big_plan = None
        if full_days_block.owner.the_type == NamedEntityTag.BIG_PLAN_MILESTONE.value:
            big_plan_milestone = await uow.get_for(BigPlanMilestone).load_by_id(
                full_days_block.owner.ref_id,
                allow_archived=allow_archived,
            )
            big_plan = await uow.get_for(BigPlan).load_by_id(
                big_plan_milestone.big_plan.ref_id,
                allow_archived=allow_archived,
            )

        return TimeEventFullDaysBlockLoadResult(
            full_days_block=full_days_block,
            schedule_event=schedule_event,
            person=person,
            contact=contact,
            occasion=occasion,
            vacation=vacation,
            big_plan_milestone=big_plan_milestone,
            big_plan=big_plan,
        )
