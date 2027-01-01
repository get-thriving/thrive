"""The command for finding the initiatives something is in."""

from jupiter.core.apps.initiatives.root import Initiative
from jupiter.core.apps.initiatives.sub.measure.measure_entry import (
    InitiativeMeasureEntry,
)
from jupiter.core.apps.initiatives.sub.measure.root import InitiativeMeasure
from jupiter.core.apps.initiatives.sub.measure.service.progress import (
    InitiativeProgressService,
)
from jupiter.core.config import JupiterLoggedInReadonlyContext
from jupiter.core.crown_entity_support import (
    JupiterFindCrownEntityArgs,
    JupiterFindCrownEntityUseCase,
)
from jupiter.core.features import WorkspaceFeature
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.use_case import readonly_use_case
from jupiter.framework.use_case_io import (
    UseCaseResultBase,
    use_case_args,
    use_case_result,
    use_case_result_part,
)


@use_case_args
class InitiativeMeasureFindForSubjectArgs(JupiterFindCrownEntityArgs):
    """Initiative measure find for subject args."""

    subject: EntityLink


@use_case_result_part
class InitiativeMeasureFindForSubjectResultEntry(UseCaseResultBase):
    """An initiative the subject is in, and how the subject is going there."""

    initiative: Initiative
    measure: InitiativeMeasureEntry


@use_case_result
class InitiativeMeasureFindForSubjectResult(UseCaseResultBase):
    """Initiative measure find for subject result."""

    entries: list[InitiativeMeasureFindForSubjectResultEntry]


@readonly_use_case(WorkspaceFeature.INITIATIVES)
class InitiativeMeasureFindForSubjectUseCase(
    JupiterFindCrownEntityUseCase[
        InitiativeMeasureFindForSubjectArgs, InitiativeMeasureFindForSubjectResult
    ]
):
    """The command for finding the initiatives something is in.

    Only those the user can read are there, and nothing says there are others.
    """

    async def _perform_transactional_read(
        self,
        uow: DomainUnitOfWork,
        context: JupiterLoggedInReadonlyContext,
        args: InitiativeMeasureFindForSubjectArgs,
    ) -> InitiativeMeasureFindForSubjectResult:
        """Execute the command's action."""
        measures = await uow.get_for(InitiativeMeasure).find_all_generic(
            allow_archived=False, subject=args.subject
        )
        if not measures:
            return InitiativeMeasureFindForSubjectResult(entries=[])

        initiatives = await self.find_all_entities(
            uow,
            context.user.ref_id,
            Initiative,
            allow_archived=False,
            filter_ref_ids=[it.initiative.ref_id for it in measures],
        )
        if not initiatives:
            return InitiativeMeasureFindForSubjectResult(entries=[])

        readable_ref_ids = {it.ref_id for it in initiatives}
        entries_by_ref_id = await InitiativeProgressService().do_it(
            uow,
            context.user,
            self._time_provider.get_current_time(),
            initiatives,
            [it for it in measures if it.initiative.ref_id in readable_ref_ids],
        )
        return InitiativeMeasureFindForSubjectResult(
            entries=[
                InitiativeMeasureFindForSubjectResultEntry(initiative=it, measure=entry)
                for it in initiatives
                for entry in entries_by_ref_id[it.ref_id]
            ]
        )
