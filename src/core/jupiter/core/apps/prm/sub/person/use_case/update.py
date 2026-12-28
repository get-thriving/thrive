"""Update a person."""

from jupiter.core.apps.prm.root import PRM
from jupiter.core.apps.prm.sub.circle.root import Circle
from jupiter.core.apps.prm.sub.person.root import Person
from jupiter.core.apps.prm.sub.person_circle_links.root import PersonCircleLink
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.eisen import Eisen
from jupiter.core.common.recurring_task_due_at_day import RecurringTaskDueAtDay
from jupiter.core.common.recurring_task_due_at_month import RecurringTaskDueAtMonth
from jupiter.core.common.recurring_task_gen_params import (
    build_gen_params_update,
)
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.scheduling_params import (
    Schedulability,
    build_scheduling_params_update,
)
from jupiter.core.common.sub.contacts.sub.contact.name import ContactName
from jupiter.core.common.sub.contacts.sub.contact.root import Contact
from jupiter.core.common.sub.contacts.sub.link.root import ContactLinkRepository
from jupiter.core.config import JupiterLoggedInMutationContext
from jupiter.core.crown_entity_support import (
    JupiterUpdateCrownEntityArgs,
    JupiterUpdateCrownEntityUseCase,
)
from jupiter.core.features import WorkspaceFeature
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.errors import InputValidationError
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.update_action import UpdateAction
from jupiter.framework.use_case import mutation_use_case
from jupiter.framework.use_case_io import (
    UseCaseResultBase,
    use_case_args,
    use_case_result,
)


@use_case_args
class PersonUpdateArgs(JupiterUpdateCrownEntityArgs):
    """PersonFindArgs."""

    ref_id: EntityId
    name: UpdateAction[ContactName]
    catch_up_period: UpdateAction[RecurringTaskPeriod | None]
    catch_up_eisen: UpdateAction[Eisen | None]
    catch_up_difficulty: UpdateAction[Difficulty | None]
    catch_up_actionable_from_day: UpdateAction[RecurringTaskDueAtDay | None]
    catch_up_actionable_from_month: UpdateAction[RecurringTaskDueAtMonth | None]
    catch_up_due_at_day: UpdateAction[RecurringTaskDueAtDay | None]
    catch_up_due_at_month: UpdateAction[RecurringTaskDueAtMonth | None]
    schedulability: UpdateAction[Schedulability]
    scheduling_event_duration_mins: UpdateAction[int | None]
    scheduling_event_count: UpdateAction[int | None]
    circle_ref_ids: UpdateAction[list[EntityId]] = UpdateAction.do_nothing()


@use_case_result
class PersonUpdateResult(UseCaseResultBase):
    """PersonUpdate result."""

    updated_person: Person
    updated_contact: Contact


@mutation_use_case(WorkspaceFeature.PRM)
class PersonUpdateUseCase(
    JupiterUpdateCrownEntityUseCase[PersonUpdateArgs, PersonUpdateResult]
):
    """The command for updating a person."""

    async def _perform_transactional_mutation(
        self,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        context: JupiterLoggedInMutationContext,
        args: PersonUpdateArgs,
    ) -> PersonUpdateResult:
        """Execute the command's action."""
        person = await self.load_entity(uow, context.user.ref_id, Person, args.ref_id)
        # Circles and links live under the person's owning PRM, not the caller's.
        prm = await uow.get_for(PRM).load_by_id(person.parent_ref_id)
        contact_link = await uow.get(ContactLinkRepository).load_optional_for_owner(
            EntityLink.std(NamedEntityTag.PERSON.value, person.ref_id),
        )
        # A person has its one contact, made with it and kept with it.
        assert contact_link is not None
        [contact_ref_id] = contact_link.contacts_ref_ids
        contact = await uow.get_for(Contact).load_by_id(contact_ref_id)

        if args.circle_ref_ids.should_change:
            desired_circle_ref_ids = set(args.circle_ref_ids.just_the_value)
            existing_links = await uow.get_for_record(PersonCircleLink).find_all(
                prm.ref_id,
            )
            existing_circle_ref_ids = {
                link.circle_ref_id
                for link in existing_links
                if link.person_ref_id == person.ref_id
            }

            # Shared writers can keep the owner's circle links, but cannot
            # retarget them without writer access to those circles.
            if desired_circle_ref_ids != existing_circle_ref_ids:
                if len(desired_circle_ref_ids) > prm.max_circles_per_person:
                    raise InputValidationError(
                        f"You can select at most {prm.max_circles_per_person} circles.",
                    )
                newly_added_circle_ref_ids = (
                    desired_circle_ref_ids - existing_circle_ref_ids
                )
                if newly_added_circle_ref_ids:
                    await self.check_entities(
                        uow,
                        context.user.ref_id,
                        Circle,
                        list(newly_added_circle_ref_ids),
                    )
                if desired_circle_ref_ids:
                    circles = await uow.get_for(Circle).find_all(
                        parent_ref_id=prm.ref_id,
                        allow_archived=False,
                        filter_ref_ids=list(desired_circle_ref_ids),
                    )
                    if len(circles) != len(desired_circle_ref_ids):
                        raise InputValidationError(
                            "Some circles do not exist in this workspace",
                        )

                for circle_ref_id in existing_circle_ref_ids - desired_circle_ref_ids:
                    await uow.get_for_record(PersonCircleLink).remove(
                        (prm.ref_id, person.ref_id, circle_ref_id)
                    )
                for circle_ref_id in newly_added_circle_ref_ids:
                    link = PersonCircleLink.new_link(
                        context.domain_context,
                        prm.ref_id,
                        person.ref_id,
                        circle_ref_id,
                    )
                    await uow.get_for_record(PersonCircleLink).create(link)

        # Change the person.
        catch_up_params = build_gen_params_update(
            person.catch_up_params,
            args.catch_up_period,
            args.catch_up_eisen,
            args.catch_up_difficulty,
            args.catch_up_actionable_from_day,
            args.catch_up_actionable_from_month,
            args.catch_up_due_at_day,
            args.catch_up_due_at_month,
        )

        person_scheduling_params = build_scheduling_params_update(
            person.scheduling_params,
            args.schedulability,
            args.scheduling_event_duration_mins,
            args.scheduling_event_count,
            args.catch_up_difficulty.or_else(
                person.catch_up_params.difficulty if person.catch_up_params else None
            ),
        )

        if args.name.should_change:
            contact = contact.update(ctx=context.domain_context, name=args.name)
            contact = await uow.get_for(Contact).save(contact)

        person = person.update(
            ctx=context.domain_context,
            contact_name=contact.name,
            catch_up_params=catch_up_params,
            scheduling_params=person_scheduling_params,
        )

        person = await uow.get_for(Person).save(person)
        await progress_reporter.mark_updated(person)

        # Only the person changes: its tasks catch up when it is synced
        # (ADR 0029).
        return PersonUpdateResult(updated_person=person, updated_contact=contact)
