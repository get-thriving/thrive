"""The workspace where everything happens."""

import abc
from collections.abc import Iterable

from jupiter.core.apps.big_plans.collection import BigPlanCollection
from jupiter.core.apps.chores.collection import ChoreCollection
from jupiter.core.apps.docs.root import DocCollection
from jupiter.core.apps.habits.collection import HabitCollection
from jupiter.core.apps.initiatives.collection import InitiativeCollection
from jupiter.core.apps.journals.collection import JournalCollection
from jupiter.core.apps.life_plan.root import LifePlan
from jupiter.core.apps.metrics.collection import MetricCollection
from jupiter.core.apps.prm.root import PRM
from jupiter.core.apps.schedule.domain import ScheduleDomain
from jupiter.core.apps.smart_lists.collection import (
    SmartListCollection,
)
from jupiter.core.apps.time_plans.domain import TimePlanDomain
from jupiter.core.apps.todo.domain import TodoDomain
from jupiter.core.apps.vacations.collection import VacationCollection
from jupiter.core.apps.working_mem.collection import (
    WorkingMemCollection,
)
from jupiter.core.common.sub.contacts.root import ContactDomain
from jupiter.core.common.sub.inbox_tasks.collection import (
    InboxTaskCollection,
)
from jupiter.core.common.sub.inbox_tasks.parent_link_namespace import (
    ALL_INBOX_TASK_SOURCE_PARENT_LINK_NAMESPACES,
    BIG_PLAN,
    CHORE,
    EMAIL_TASK,
    HABIT,
    JOURNAL,
    LIFE_PLAN_EVAL,
    METRIC,
    PERSON_CATCH_UP,
    PERSON_OCCASION,
    SLACK_TASK,
    TIME_PLAN,
    TODO_TASK,
    WORKING_MEM_CLEANUP,
)
from jupiter.core.common.sub.locations.root import LocationDomain
from jupiter.core.common.sub.notes.collection import NoteCollection
from jupiter.core.common.sub.publish.root import PublishDomain
from jupiter.core.common.sub.search.domain import SearchDomain
from jupiter.core.common.sub.tags.root import TagDomain
from jupiter.core.common.sub.time_events.domain import TimeEventDomain
from jupiter.core.features import (
    WorkspaceFeature,
    WorkspaceFeatureFlags,
    WorkspaceFeatureFlagsControls,
)
from jupiter.core.gc.log import GCLog
from jupiter.core.gen.log import GenLog
from jupiter.core.home.config import HomeConfig
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.push_integrations.group import (
    PushIntegrationGroup,
)
from jupiter.core.stats.log import StatsLog
from jupiter.core.workspaces.name import WorkspaceName
from jupiter.framework.context import DomainContext
from jupiter.framework.entity import (
    ContainsOne,
    IsRefId,
    RootEntity,
    create_entity_action,
    entity,
    update_entity_action,
)
from jupiter.framework.storage.repository import (
    EntityAlreadyExistsError,
    EntityNotFoundError,
    RootEntityRepository,
)
from jupiter.framework.update_action import UpdateAction


@entity
class Workspace(RootEntity):
    """The workspace where everything happens."""

    name: WorkspaceName
    feature_flags: WorkspaceFeatureFlags

    inbox_task_collection = ContainsOne(InboxTaskCollection, workspace_ref_id=IsRefId())
    home_config = ContainsOne(HomeConfig, workspace_ref_id=IsRefId())
    working_mem_collection = ContainsOne(
        WorkingMemCollection, workspace_ref_id=IsRefId()
    )
    time_plan_domain = ContainsOne(TimePlanDomain, workspace_ref_id=IsRefId())
    todo_domain = ContainsOne(TodoDomain, workspace_ref_id=IsRefId())
    schedule = ContainsOne(ScheduleDomain, workspace_ref_id=IsRefId())
    habit_collection = ContainsOne(HabitCollection, workspace_ref_id=IsRefId())
    chore_collection = ContainsOne(ChoreCollection, workspace_ref_id=IsRefId())
    big_plan_collection = ContainsOne(BigPlanCollection, workspace_ref_id=IsRefId())
    initiative_collection = ContainsOne(
        InitiativeCollection, workspace_ref_id=IsRefId()
    )
    journal_collection = ContainsOne(JournalCollection, workspace_ref_id=IsRefId())
    doc_collection = ContainsOne(DocCollection, workspace_ref_id=IsRefId())
    vacation_collection = ContainsOne(VacationCollection, workspace_ref_id=IsRefId())
    life_plan = ContainsOne(LifePlan, workspace_ref_id=IsRefId())
    smart_list_collection = ContainsOne(SmartListCollection, workspace_ref_id=IsRefId())
    metric_collection = ContainsOne(MetricCollection, workspace_ref_id=IsRefId())
    prm = ContainsOne(PRM, workspace_ref_id=IsRefId())
    push_integration_group = ContainsOne(
        PushIntegrationGroup, workspace_ref_id=IsRefId()
    )

    note_collection = ContainsOne(NoteCollection, workspace_ref_id=IsRefId())
    time_event_domain = ContainsOne(TimeEventDomain, workspace_ref_id=IsRefId())
    tag_domain = ContainsOne(TagDomain, workspace_ref_id=IsRefId())
    contact_domain = ContainsOne(ContactDomain, workspace_ref_id=IsRefId())
    location_domain = ContainsOne(LocationDomain, workspace_ref_id=IsRefId())

    gc_log = ContainsOne(GCLog, workspace_ref_id=IsRefId())
    gen_log = ContainsOne(GenLog, workspace_ref_id=IsRefId())
    stats_log = ContainsOne(StatsLog, workspace_ref_id=IsRefId())
    search_domain = ContainsOne(SearchDomain, workspace_ref_id=IsRefId())
    publish_domain = ContainsOne(PublishDomain, workspace_ref_id=IsRefId())

    @staticmethod
    @create_entity_action
    def new_workspace(
        ctx: DomainContext,
        name: WorkspaceName,
        feature_flag_controls: WorkspaceFeatureFlagsControls,
        feature_flags: WorkspaceFeatureFlags,
    ) -> "Workspace":
        """Create a new workspace."""
        return Workspace._create(
            ctx,
            name=name,
            feature_flags=feature_flag_controls.validate_and_complete(
                feature_flags_delta=feature_flags, current_feature_flags={}
            ),
        )

    @update_entity_action
    def update(
        self,
        ctx: DomainContext,
        name: UpdateAction[WorkspaceName],
    ) -> "Workspace":
        """Update properties of the workspace."""
        return self._new_version(
            ctx,
            name=name.or_else(self.name),
        )

    @update_entity_action
    def change_feature_flags(
        self,
        ctx: DomainContext,
        feature_flag_controls: WorkspaceFeatureFlagsControls,
        feature_flags: WorkspaceFeatureFlags,
    ) -> "Workspace":
        """Change the feature settings for this workspace."""
        return self._new_version(
            ctx,
            feature_flags=feature_flag_controls.validate_and_complete(
                feature_flags_delta=feature_flags,
                current_feature_flags=self.feature_flags,
            ),
        )

    def is_feature_available(self, feature: WorkspaceFeature) -> bool:
        """Check if a feature is available in this workspace."""
        return self.feature_flags[feature]

    def infer_entity_tags_for_enabled_features(
        self, filter_entity_tags: Iterable[NamedEntityTag] | None = None
    ) -> list[NamedEntityTag]:
        """Filter and complete a set of entity tags according to the enabled features."""
        # Keep in sync with ts:webui:interEntityTagsForEnabledFeatures
        all_entity_tags = filter_entity_tags or [s for s in NamedEntityTag]
        inferred_entity_tags: list[NamedEntityTag] = []
        for entity_tag in all_entity_tags:
            if entity_tag is NamedEntityTag.TODO_TASK and self.is_feature_available(
                WorkspaceFeature.TODO_TASK
            ):
                inferred_entity_tags.append(entity_tag)
            elif entity_tag is NamedEntityTag.WORKING_MEM and self.is_feature_available(
                WorkspaceFeature.WORKING_MEM
            ):
                inferred_entity_tags.append(entity_tag)
            elif entity_tag is NamedEntityTag.TIME_PLAN and self.is_feature_available(
                WorkspaceFeature.TIME_PLANS
            ):
                inferred_entity_tags.append(entity_tag)
            elif (
                entity_tag is NamedEntityTag.TIME_PLAN_ACTIVITY
                and self.is_feature_available(WorkspaceFeature.TIME_PLANS)
            ):
                inferred_entity_tags.append(entity_tag)
            elif (
                entity_tag is NamedEntityTag.SCHEDULE_STREAM
                and self.is_feature_available(WorkspaceFeature.SCHEDULE)
            ):
                inferred_entity_tags.append(entity_tag)
            elif (
                entity_tag is NamedEntityTag.SCHEDULE_EXPORT
                and self.is_feature_available(WorkspaceFeature.SCHEDULE)
            ):
                inferred_entity_tags.append(entity_tag)
            elif (
                entity_tag is NamedEntityTag.SCHEDULE_EVENT_IN_DAY
                and self.is_feature_available(WorkspaceFeature.SCHEDULE)
            ):
                inferred_entity_tags.append(entity_tag)
            elif (
                entity_tag is NamedEntityTag.SCHEDULE_EVENT_FULL_DAYS_BLOCK
                and self.is_feature_available(WorkspaceFeature.SCHEDULE)
            ):
                inferred_entity_tags.append(entity_tag)
            elif entity_tag is NamedEntityTag.HABIT and self.is_feature_available(
                WorkspaceFeature.HABITS
            ):
                inferred_entity_tags.append(entity_tag)
            elif entity_tag is NamedEntityTag.HABIT_STACK and self.is_feature_available(
                WorkspaceFeature.HABITS
            ):
                inferred_entity_tags.append(entity_tag)
            elif entity_tag is NamedEntityTag.CHORE and self.is_feature_available(
                WorkspaceFeature.CHORES
            ):
                inferred_entity_tags.append(entity_tag)
            elif entity_tag is NamedEntityTag.CHORE_STACK and self.is_feature_available(
                WorkspaceFeature.CHORES
            ):
                inferred_entity_tags.append(entity_tag)
            elif entity_tag is NamedEntityTag.BIG_PLAN and self.is_feature_available(
                WorkspaceFeature.BIG_PLANS
            ):
                inferred_entity_tags.append(entity_tag)
            elif (
                entity_tag is NamedEntityTag.BIG_PLAN_MILESTONE
                and self.is_feature_available(WorkspaceFeature.BIG_PLANS)
            ):
                inferred_entity_tags.append(entity_tag)
            elif entity_tag is NamedEntityTag.INITIATIVE and self.is_feature_available(
                WorkspaceFeature.INITIATIVES
            ):
                inferred_entity_tags.append(entity_tag)
            elif entity_tag is NamedEntityTag.JOURNAL and self.is_feature_available(
                WorkspaceFeature.JOURNALS
            ):
                inferred_entity_tags.append(entity_tag)
            elif entity_tag is NamedEntityTag.DOC and self.is_feature_available(
                WorkspaceFeature.DOCS
            ):
                inferred_entity_tags.append(entity_tag)
            elif entity_tag is NamedEntityTag.VACATION and self.is_feature_available(
                WorkspaceFeature.VACATIONS
            ):
                inferred_entity_tags.append(entity_tag)
            elif entity_tag is NamedEntityTag.TRAVEL_WISH and self.is_feature_available(
                WorkspaceFeature.VACATIONS
            ):
                inferred_entity_tags.append(entity_tag)
            elif entity_tag is NamedEntityTag.ASPECT and self.is_feature_available(
                WorkspaceFeature.LIFE_PLAN
            ):
                inferred_entity_tags.append(entity_tag)
            elif entity_tag is NamedEntityTag.CHAPTER and self.is_feature_available(
                WorkspaceFeature.LIFE_PLAN
            ):
                inferred_entity_tags.append(entity_tag)
            elif entity_tag is NamedEntityTag.GOAL and self.is_feature_available(
                WorkspaceFeature.LIFE_PLAN
            ):
                inferred_entity_tags.append(entity_tag)
            elif entity_tag is NamedEntityTag.VISION and self.is_feature_available(
                WorkspaceFeature.LIFE_PLAN
            ):
                inferred_entity_tags.append(entity_tag)
            elif entity_tag is NamedEntityTag.SMART_LIST and self.is_feature_available(
                WorkspaceFeature.SMART_LISTS
            ):
                inferred_entity_tags.append(entity_tag)
            elif (
                entity_tag is NamedEntityTag.SMART_LIST_ITEM
                and self.is_feature_available(WorkspaceFeature.SMART_LISTS)
            ):
                inferred_entity_tags.append(entity_tag)
            elif entity_tag is NamedEntityTag.METRIC and self.is_feature_available(
                WorkspaceFeature.METRICS
            ):
                inferred_entity_tags.append(entity_tag)
            elif (
                entity_tag is NamedEntityTag.METRIC_ENTRY
                and self.is_feature_available(WorkspaceFeature.METRICS)
            ):
                inferred_entity_tags.append(entity_tag)
            elif entity_tag is NamedEntityTag.PERSON and self.is_feature_available(
                WorkspaceFeature.PRM
            ):
                inferred_entity_tags.append(entity_tag)
            elif entity_tag is NamedEntityTag.CIRCLE and self.is_feature_available(
                WorkspaceFeature.PRM
            ):
                inferred_entity_tags.append(entity_tag)
            elif entity_tag is NamedEntityTag.SLACK_TASK and self.is_feature_available(
                WorkspaceFeature.SLACK_TASKS
            ):
                inferred_entity_tags.append(entity_tag)
            elif entity_tag is NamedEntityTag.EMAIL_TASK and self.is_feature_available(
                WorkspaceFeature.EMAIL_TASKS
            ):
                inferred_entity_tags.append(entity_tag)
        return inferred_entity_tags

    def infer_sources_for_enabled_features(
        self,
        filter_parent_link_namespaces: Iterable[str] | None = None,
    ) -> list[str]:
        """Filter and complete a set of sources according to the enabled features."""
        # Keep in sync with ts:webui:inferSourcesForEnabledFeatures
        all_sources = list(
            filter_parent_link_namespaces
            or ALL_INBOX_TASK_SOURCE_PARENT_LINK_NAMESPACES
        )
        inferred_sources: list[str] = []
        for source in all_sources:
            if source == TODO_TASK:
                inferred_sources.append(source)
            elif source == WORKING_MEM_CLEANUP and self.is_feature_available(
                WorkspaceFeature.WORKING_MEM
            ):
                inferred_sources.append(source)
            elif source == TIME_PLAN and self.is_feature_available(
                WorkspaceFeature.TIME_PLANS
            ):
                inferred_sources.append(source)
            elif source == JOURNAL and self.is_feature_available(
                WorkspaceFeature.JOURNALS
            ):
                inferred_sources.append(source)
            elif source == HABIT and self.is_feature_available(WorkspaceFeature.HABITS):
                inferred_sources.append(source)
            elif source == CHORE and self.is_feature_available(WorkspaceFeature.CHORES):
                inferred_sources.append(source)
            elif source == BIG_PLAN and self.is_feature_available(
                WorkspaceFeature.BIG_PLANS
            ):
                inferred_sources.append(source)
            elif source == METRIC and self.is_feature_available(
                WorkspaceFeature.METRICS
            ):
                inferred_sources.append(source)
            elif source == LIFE_PLAN_EVAL and self.is_feature_available(
                WorkspaceFeature.LIFE_PLAN
            ):
                inferred_sources.append(source)
            elif source == PERSON_OCCASION and self.is_feature_available(
                WorkspaceFeature.PRM
            ):
                inferred_sources.append(source)
            elif source == PERSON_CATCH_UP and self.is_feature_available(
                WorkspaceFeature.PRM
            ):
                inferred_sources.append(source)
            elif source == SLACK_TASK and self.is_feature_available(
                WorkspaceFeature.SLACK_TASKS
            ):
                inferred_sources.append(source)
            elif source == EMAIL_TASK and self.is_feature_available(
                WorkspaceFeature.EMAIL_TASKS
            ):
                inferred_sources.append(source)
        return inferred_sources


class WorkspaceNotFoundError(EntityNotFoundError):
    """Error raised when a workspace is not found."""


class WorkspaceAlreadyExistsError(EntityAlreadyExistsError):
    """Error raised when a workspace already exists for a user."""


class WorkspaceRepository(RootEntityRepository[Workspace], abc.ABC):
    """A repository for workspaces."""
