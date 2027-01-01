"""Something that is removed leaves the initiatives it is in."""

from jupiter.core.apps.initiatives.sub.measure.root import InitiativeMeasure
from jupiter.core.apps.initiatives.sub.measure.subject import INITIATIVE_SUBJECT_KINDS
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.context import DomainContext
from jupiter.framework.entity import Entity
from jupiter.framework.storage.removal_hook import RemovalHook
from jupiter.framework.storage.repository import DomainUnitOfWork


class InitiativeMeasureRemovalHook(RemovalHook):
    """Remove the outcomes and efforts that were of a removed entity.

    So the apps of what can be in an initiative need not know there are any.
    """

    async def entity_removed(
        self, ctx: DomainContext, uow: DomainUnitOfWork, entity: Entity
    ) -> None:
        """Take the entity out of every initiative it is in."""
        the_type = type(entity).__name__
        if the_type not in INITIATIVE_SUBJECT_KINDS:
            return
        measures = uow.get_for(InitiativeMeasure)
        for measure in await measures.find_all_generic(
            allow_archived=True, subject=EntityLink.std(the_type, entity.ref_id)
        ):
            await measures.remove(ctx, measure.ref_id)
