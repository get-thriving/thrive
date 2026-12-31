import { InDayBlockCreatePanel } from "@jupiter/core/apps/calendar/component/in-day-block-create-panel";
import type {
  ActionFunctionArgs,
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { redirect } from "react-router";
import { z } from "zod";
import { aDateSchema } from "@jupiter/core/common/adate-schema";
import { parseForm, parseQuery } from "zodix";
import {
  parseTimeEventBufferMins,
  timeEventInDayBlockParamsToUtc,
} from "@jupiter/core/common/sub/time_events/time-event";
import { calendarLeafReturnLocation } from "@jupiter/core/apps/calendar/component/calendar-navigation";
import { makeLeafErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { DisplayType } from "@jupiter/core/infra/component/use-nested-entities";
import { timePlanActivityTargetNameForEvent } from "#/core/apps/time_plans/sub/activity/root";
import { habitActivitiesForStackMembers } from "#/core/apps/time_plans/sub/activity/habit-chore-group";
import { isTimePlanActivityHabitStackTarget } from "#/core/apps/time_plans/sub/activity/target-wire";
import { handleActionApiError } from "@jupiter/core/infra/errors.server";
import { standardShouldRevalidate } from "@jupiter/core/infra/should-revalidate";
import { useLoaderDataSafeForAnimation } from "@jupiter/core/infra/component/use-loader-data-for-animation";
import { getLoggedInApiClient } from "@jupiter/core/infra/api-clients.server";

const ParamsSchema = z.object({});

const QuerySchema = z.object({
  timePlanActivityRefId: z.string(),
  timePlanRefId: z.string(),
  date: aDateSchema.optional(),
});

const CreateFormSchema = z.object({
  userTimezone: z.string(),
  startDate: z.string(),
  startTimeInDay: z.string().optional(),
  durationMins: z.string().transform((v) => parseInt(v, 10)),
  bufferBeforeMins: z.string().optional(),
  bufferAfterMins: z.string().optional(),
});

export const handle = {
  displayType: DisplayType.LEAF,
  label: "New time event for time plan activity",
};

export async function loader({ request }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const query = parseQuery(request, QuerySchema);

  const activityResponse = await apiClient.timePlans.timePlanActivityLoadTarget(
    {
      ref_id: query.timePlanActivityRefId,
      allow_archived: true,
    },
  );

  return {
    date: query.date,
    timePlanActivity: activityResponse.time_plan_activity,
    targetInboxTask: activityResponse.target_inbox_task,
    targetBigPlan: activityResponse.target_big_plan,
    targetTodoTask: activityResponse.target_todo_task,
    targetHabit: activityResponse.target_habit,
    targetHabitStack: activityResponse.target_habit_stack,
    targetChore: activityResponse.target_chore,
    targetChoreStack: activityResponse.target_chore_stack,
  };
}

export async function action({ request }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const query = parseQuery(request, QuerySchema);
  const form = await parseForm(request, CreateFormSchema);

  try {
    const activityResponse =
      await apiClient.timePlans.timePlanActivityLoadTarget({
        ref_id: query.timePlanActivityRefId,
        allow_archived: true,
      });

    if (
      isTimePlanActivityHabitStackTarget(
        activityResponse.time_plan_activity.target,
      ) &&
      activityResponse.target_habit_stack
    ) {
      const timePlanResult = await apiClient.timePlans.timePlanLoad({
        ref_id: query.timePlanRefId,
        allow_archived: true,
        include_targets: true,
        include_completed_nontarget: false,
        include_other_time_plans: false,
      });
      const memberActivities = habitActivitiesForStackMembers(
        timePlanResult.activities,
        activityResponse.habit_stack_members,
      );
      const { startDate, startTimeInDay } = timeEventInDayBlockParamsToUtc(
        form,
        form.userTimezone,
      );
      for (const memberActivity of memberActivities) {
        await apiClient.timeEvents.timeEventInDayBlockCreateForTimePlanActivity(
          {
            time_plan_activity_ref_id: memberActivity.ref_id,
            start_date: startDate,
            start_time_in_day: startTimeInDay ?? "",
            duration_mins: form.durationMins,
            buffer_before_mins: parseTimeEventBufferMins(form.bufferBeforeMins),
            buffer_after_mins: parseTimeEventBufferMins(form.bufferAfterMins),
          },
        );
      }
    } else {
      const { startDate, startTimeInDay } = timeEventInDayBlockParamsToUtc(
        form,
        form.userTimezone,
      );

      await apiClient.timeEvents.timeEventInDayBlockCreateForTimePlanActivity({
        time_plan_activity_ref_id: query.timePlanActivityRefId,
        start_date: startDate,
        start_time_in_day: startTimeInDay ?? "",
        duration_mins: form.durationMins,
        buffer_before_mins: parseTimeEventBufferMins(form.bufferBeforeMins),
        buffer_after_mins: parseTimeEventBufferMins(form.bufferAfterMins),
      });
    }

    return redirect(
      `/app/workspace/apps/time-plans/${query.timePlanRefId}/${query.timePlanActivityRefId}`,
    );
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export default function TimeEventInDayBlockCreateForTimePlanActivity() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();

  return (
    <InDayBlockCreatePanel
      name={timePlanActivityTargetNameForEvent(
        loaderData.targetInboxTask,
        loaderData.targetBigPlan,
        loaderData.timePlanActivity.ref_id,
        loaderData.targetTodoTask,
        loaderData.targetHabit,
        loaderData.targetChore,
        loaderData.targetHabitStack,
        loaderData.targetChoreStack,
      )}
      archived={loaderData.timePlanActivity.archived}
    />
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  (_params, searchParams) => calendarLeafReturnLocation(searchParams),
  ParamsSchema,
  {
    error: () =>
      `There was an error creating the event in day! Please try again!`,
  },
);
