import { InDayBlockCreatePanel } from "@jupiter/core/apps/calendar/component/in-day-block-create-panel";
import { calendarLeafReturnLocation } from "@jupiter/core/apps/calendar/component/calendar-navigation";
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
import { makeLeafErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { DisplayType } from "@jupiter/core/infra/component/use-nested-entities";
import { handleActionApiError } from "@jupiter/core/infra/errors.server";
import { standardShouldRevalidate } from "@jupiter/core/infra/should-revalidate";
import { useLoaderDataSafeForAnimation } from "@jupiter/core/infra/component/use-loader-data-for-animation";
import { getLoggedInApiClient } from "@jupiter/core/infra/api-clients.server";

const ParamsSchema = z.object({});

const QuerySchema = z.object({
  habitStackRefId: z.string(),
  timePlanReason: z.literal("for-time-plan").optional(),
  timePlanRefId: z.string().optional(),
  timePlanActivityRefId: z.string().optional(),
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
  label: "New time event for habit stack",
};

export async function loader({ request }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const query = parseQuery(request, QuerySchema);

  const habitStackResponse = await apiClient.habits.habitStackLoad({
    ref_id: query.habitStackRefId,
    allow_archived: true,
  });

  const timePlanReason = query.timePlanReason || "standard";

  if (timePlanReason === "for-time-plan") {
    if (!query.timePlanRefId) {
      throw new Response("Missing Time Plan Ref Id", { status: 400 });
    }
    if (!query.timePlanActivityRefId) {
      throw new Response("Missing Time Plan Activity Ref Id", { status: 400 });
    }
  }

  return {
    date: query.date,
    habitStack: habitStackResponse.habit_stack,
  };
}

export async function action({ request }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const query = parseQuery(request, QuerySchema);
  const form = await parseForm(request, CreateFormSchema);

  try {
    const timePlanReason = query.timePlanReason || "standard";

    if (timePlanReason === "for-time-plan") {
      if (!query.timePlanRefId) {
        throw new Response("Missing Time Plan Ref Id", { status: 400 });
      }
      if (!query.timePlanActivityRefId) {
        throw new Response("Missing Time Plan Activity Ref Id", {
          status: 400,
        });
      }
    }

    const { startDate, startTimeInDay } = timeEventInDayBlockParamsToUtc(
      form,
      form.userTimezone,
    );

    await apiClient.timeEvents.timeEventInDayBlockCreateForHabitStack({
      habit_stack_ref_id: query.habitStackRefId,
      start_date: startDate,
      start_time_in_day: startTimeInDay ?? "",
      duration_mins: form.durationMins,
      buffer_before_mins: parseTimeEventBufferMins(form.bufferBeforeMins),
      buffer_after_mins: parseTimeEventBufferMins(form.bufferAfterMins),
    });

    switch (timePlanReason) {
      case "for-time-plan":
        return redirect(
          `/app/workspace/apps/time-plans/${query.timePlanRefId}/${query.timePlanActivityRefId}`,
        );
      case "standard":
        return redirect(
          `/app/workspace/apps/habits/stacks/${query.habitStackRefId}`,
        );
    }
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export default function TimeEventInDayBlockCreateForHabitStack() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();

  return (
    <InDayBlockCreatePanel
      name={loaderData.habitStack.name}
      archived={loaderData.habitStack.archived}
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
