"""An outcome or an effort of an initiative."""

from jupiter.core.apps.initiatives.sub.measure.role import InitiativeMeasureRole
from jupiter.core.apps.initiatives.sub.measure.subject import check_subject
from jupiter.core.apps.initiatives.sub.measure.target.one_of import (
    OneOfInitiativeTarget,
)
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.base.entity_name import EntityName
from jupiter.framework.context import DomainContext
from jupiter.framework.entity import (
    LeafSupportEntity,
    ParentLink,
    create_entity_action,
    entity,
    update_entity_action,
)
from jupiter.framework.update_action import UpdateAction


@entity("Initiative")
class InitiativeMeasure(LeafSupportEntity):
    """An outcome or an effort of an initiative, and what is wanted of it.

    Its subject is a metric, smart list, big plan, habit or chore, which it does
    not own.
    """

    initiative: ParentLink
    role: InitiativeMeasureRole
    subject: EntityLink
    target: OneOfInitiativeTarget

    @staticmethod
    @create_entity_action
    def new_measure(
        ctx: DomainContext,
        initiative_ref_id: EntityId,
        role: InitiativeMeasureRole,
        subject: EntityLink,
        target: OneOfInitiativeTarget,
    ) -> "InitiativeMeasure":
        """Put something in an initiative."""
        check_subject(subject, target)
        return InitiativeMeasure._create(
            ctx,
            name=EntityName(f"Measure of {subject.the_type} {subject.ref_id}"),
            initiative=ParentLink(initiative_ref_id),
            role=role,
            subject=subject,
            target=target,
        )

    @update_entity_action
    def update(
        self,
        ctx: DomainContext,
        role: UpdateAction[InitiativeMeasureRole],
        target: UpdateAction[OneOfInitiativeTarget],
    ) -> "InitiativeMeasure":
        """Change its role or what is wanted of it, but not what it is of."""
        new_target = target.or_else(self.target)
        check_subject(self.subject, new_target)
        return self._new_version(
            ctx,
            role=role.or_else(self.role),
            target=new_target,
        )
