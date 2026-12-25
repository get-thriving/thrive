import { Fragment, useContext } from "react";
import type {
  BigPlan,
  BigPlanStats,
  EntityId,
  GoalSummary,
  Habit,
  HabitStack,
  Chore,
  ChoreStack,
  InboxTask,
  AspectSummary,
  TimeEventInDayBlock,
  TimePlan,
  TimePlanActivity,
  TimePlanActivityDoneness,
  TimePlanActivityFeasability,
  TimePlanActivityKind,
  TodoTask,
} from "@jupiter/webapi-client";

import { computeAspectHierarchicalNameFromRoot } from "#/core/apps/life_plan/sub/aspects/root";
import {
  filterActivitiesForAspect,
  goalRefIdForActivity as resolveGoalRefIdForActivity,
} from "#/core/apps/time_plans/sub/activity/group-by-parent";
import { computeGoalHierarchicalNameFromRoot } from "#/core/apps/life_plan/sub/goals/root";
import { StandardDivider } from "#/core/infra/component/standard-divider";
import { TimePlanTimelineActivityBars } from "#/core/apps/time_plans/sub/activity/component/timeline";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";

interface TimePlanTimelineByAspectAndGoalActivitiesProps {
  timePlan: TimePlan;
  mustDoActivities: TimePlanActivity[];
  otherActivities: TimePlanActivity[];
  targetInboxTasksByRefId: Map<string, InboxTask>;
  targetBigPlansByRefId: Map<string, BigPlan>;
  bigPlanStatsByRefId?: Map<string, BigPlanStats>;
  targetTodoTasksByRefId: Map<string, TodoTask>;
  targetHabitsByRefId: Map<string, Habit>;
  targetHabitStacksByRefId?: Map<string, HabitStack>;
  targetChoreStacksByRefId?: Map<string, ChoreStack>;
  targetChoresByRefId: Map<string, Chore>;
  activityDoneness: Record<string, TimePlanActivityDoneness>;
  timeEventsByRefId: Map<string, TimeEventInDayBlock[]>;
  selectedKinds: TimePlanActivityKind[];
  selectedFeasabilities: TimePlanActivityFeasability[];
  selectedDoneness: boolean[];
  aspects: AspectSummary[];
  aspectsByRefId: Map<string, AspectSummary>;
  goals: GoalSummary[];
  goalsByRefId: Map<EntityId, GoalSummary>;
  showEmptyGroups?: boolean;
}

export function TimePlanTimelineByAspectAndGoalActivities(
  props: TimePlanTimelineByAspectAndGoalActivitiesProps,
) {
  const topLevelInfo = useContext(TopLevelInfoContext);
  const groupingMaps = {
    targetInboxTasksByRefId: props.targetInboxTasksByRefId,
    targetBigPlansByRefId: props.targetBigPlansByRefId,
    targetTodoTasksByRefId: props.targetTodoTasksByRefId,
    targetHabitsByRefId: props.targetHabitsByRefId,
    targetHabitStacksByRefId: props.targetHabitStacksByRefId,
    targetChoreStacksByRefId: props.targetChoreStacksByRefId,
    targetChoresByRefId: props.targetChoresByRefId,
  };

  function goalRefIdForActivity(activity: TimePlanActivity): EntityId | null {
    return resolveGoalRefIdForActivity(
      activity,
      props.targetInboxTasksByRefId,
      props.targetBigPlansByRefId,
      props.targetTodoTasksByRefId,
      props.targetHabitsByRefId,
      props.targetChoresByRefId,
      props.targetHabitStacksByRefId,
      props.targetChoreStacksByRefId,
    );
  }

  return (
    <>
      {props.mustDoActivities.length > 0 && (
        <>
          <StandardDivider title="Must Do" size="large" />
          <TimePlanTimelineActivityBars
            timePlan={props.timePlan}
            activities={props.mustDoActivities}
            topLevelToday={topLevelInfo.today}
            inboxTasksByRefId={props.targetInboxTasksByRefId}
            bigPlansByRefId={props.targetBigPlansByRefId}
            bigPlanStatsByRefId={props.bigPlanStatsByRefId}
            todoTasksByRefId={props.targetTodoTasksByRefId}
            habitsByRefId={props.targetHabitsByRefId}
            habitStacksByRefId={props.targetHabitStacksByRefId}
            choreStacksByRefId={props.targetChoreStacksByRefId}
            choresByRefId={props.targetChoresByRefId}
            activityDoneness={props.activityDoneness}
            timeEventsByRefId={props.timeEventsByRefId}
            filterKind={props.selectedKinds}
            filterFeasability={props.selectedFeasabilities}
            filterDoneness={props.selectedDoneness}
          />
        </>
      )}

      {props.aspects.map((aspect) => {
        const aspectActivities = filterActivitiesForAspect(
          props.otherActivities,
          aspect,
          groupingMaps,
        );

        if (aspectActivities.length === 0 && !props.showEmptyGroups) {
          return null;
        }

        const fullAspectName = computeAspectHierarchicalNameFromRoot(
          aspect,
          props.aspectsByRefId,
        );

        const aspectGoals = props.goals.filter(
          (g) => g.aspect_ref_id === aspect.ref_id,
        );

        const activitiesByGoalRefId = new Map<EntityId, TimePlanActivity[]>();
        const noGoalActivities: TimePlanActivity[] = [];
        for (const activity of aspectActivities) {
          const goalRefId = goalRefIdForActivity(activity);
          if (!goalRefId) {
            noGoalActivities.push(activity);
            continue;
          }
          const existing = activitiesByGoalRefId.get(goalRefId) ?? [];
          existing.push(activity);
          activitiesByGoalRefId.set(goalRefId, existing);
        }

        return (
          <Fragment key={`aspect-${aspect.ref_id}`}>
            <StandardDivider title={fullAspectName} size="large" />

            {aspectGoals.map((goal) => {
              const goalActivities = activitiesByGoalRefId.get(
                goal.ref_id as EntityId,
              );
              if (
                (!goalActivities || goalActivities.length === 0) &&
                !props.showEmptyGroups
              ) {
                return null;
              }

              return (
                <Fragment key={`aspect-${aspect.ref_id}-goal-${goal.ref_id}`}>
                  <StandardDivider
                    title={computeGoalHierarchicalNameFromRoot(
                      goal,
                      props.goalsByRefId,
                    )}
                    size="medium"
                  />
                  <TimePlanTimelineActivityBars
                    timePlan={props.timePlan}
                    activities={goalActivities ?? []}
                    topLevelToday={topLevelInfo.today}
                    inboxTasksByRefId={props.targetInboxTasksByRefId}
                    bigPlansByRefId={props.targetBigPlansByRefId}
                    bigPlanStatsByRefId={props.bigPlanStatsByRefId}
                    todoTasksByRefId={props.targetTodoTasksByRefId}
                    habitsByRefId={props.targetHabitsByRefId}
                    habitStacksByRefId={props.targetHabitStacksByRefId}
                    choreStacksByRefId={props.targetChoreStacksByRefId}
                    choresByRefId={props.targetChoresByRefId}
                    activityDoneness={props.activityDoneness}
                    timeEventsByRefId={props.timeEventsByRefId}
                    filterKind={props.selectedKinds}
                    filterFeasability={props.selectedFeasabilities}
                    filterDoneness={props.selectedDoneness}
                  />
                </Fragment>
              );
            })}

            {(noGoalActivities.length > 0 || props.showEmptyGroups) && (
              <>
                <StandardDivider title="No Goal" size="medium" />
                <TimePlanTimelineActivityBars
                  timePlan={props.timePlan}
                  activities={noGoalActivities}
                  topLevelToday={topLevelInfo.today}
                  inboxTasksByRefId={props.targetInboxTasksByRefId}
                  bigPlansByRefId={props.targetBigPlansByRefId}
                  bigPlanStatsByRefId={props.bigPlanStatsByRefId}
                  todoTasksByRefId={props.targetTodoTasksByRefId}
                  habitsByRefId={props.targetHabitsByRefId}
                  habitStacksByRefId={props.targetHabitStacksByRefId}
                  choreStacksByRefId={props.targetChoreStacksByRefId}
                  choresByRefId={props.targetChoresByRefId}
                  activityDoneness={props.activityDoneness}
                  timeEventsByRefId={props.timeEventsByRefId}
                  filterKind={props.selectedKinds}
                  filterFeasability={props.selectedFeasabilities}
                  filterDoneness={props.selectedDoneness}
                />
              </>
            )}
          </Fragment>
        );
      })}
    </>
  );
}
