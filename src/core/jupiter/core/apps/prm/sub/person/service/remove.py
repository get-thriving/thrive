"""Remove a person."""

from jupiter.core.apps.prm.root import PRM
from jupiter.core.apps.prm.sub.person.root import Person
from jupiter.core.apps.prm.sub.person.sub.occasion.root import Occasion
from jupiter.core.apps.prm.sub.person.sub.occasion.service.remove import (
    OccasionRemoveService,
)
from jupiter.core.apps.prm.sub.person_circle_links.root import PersonCircleLink
from jupiter.core.common.sub.inbox_tasks.root import InboxTaskRepository
from jupiter.core.common.sub.inbox_tasks.service.remove import InboxTaskRemoveService
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.context import DomainContext
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.utils.generic_crown_remover import generic_crown_remover


class PersonRemoveService:
    """The command for removing a person."""

    async def do_it(
        self,
        ctx: DomainContext,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        prm: PRM,
        person: Person,
    ) -> None:
        """Remove a person, their occasions and all that hangs off them.

        Callers must have already authorized write access to the person via ACL.
        The catch up tasks go through the inbox task remover, which also drops
        the time plan activities that point at them. The circle links belong to
        the PRM the person is in, so they go here.
        """
        occasions = await uow.get_for(Occasion).find_all(
            person.ref_id, allow_archived=True
        )
        for occasion in occasions:
            await OccasionRemoveService().do_it(
                ctx, uow, progress_reporter, occasion.ref_id
            )

        inbox_tasks = await uow.get(
            InboxTaskRepository
        ).find_all_for_owner_created_desc(
            owner=EntityLink.std(NamedEntityTag.PERSON.value, person.ref_id),
            allow_archived=True,
        )
        for inbox_task in inbox_tasks:
            await InboxTaskRemoveService().do_it(
                ctx, uow, progress_reporter, inbox_task
            )

        for link in await uow.get_for_record(PersonCircleLink).find_all(prm.ref_id):
            if link.person_ref_id != person.ref_id:
                continue
            await uow.get_for_record(PersonCircleLink).remove(link.raw_key)

        # The rest of what the person owns (their note, links and publishing)
        # goes the generic way.
        await generic_crown_remover(ctx, uow, progress_reporter, Person, person.ref_id)
