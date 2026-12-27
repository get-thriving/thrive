import type { SchedulingParams } from "@jupiter/webapi-client";
import {
  InboxTaskStatus,
  RecurringTaskPeriod,
  WorkspaceFeature,
} from "@jupiter/webapi-client";
import type {
  ActionFunctionArgs,
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { useActionData, useNavigation } from "react-router";
import { useContext } from "react";
import { z } from "zod";
import { parseForm } from "zodix";

import {
  WORKING_MEM_CLEANUP_TASK_DIFFICULTY,
  sortInboxTasksNaturally,
} from "#/core/common/sub/inbox_tasks/root";
import { InboxTaskStack } from "#/core/common/sub/inbox_tasks/component/stack";
import { useMarkInboxTask } from "#/core/common/sub/inbox_tasks/use-mark-inbox-task";
import { noErrorNoData } from "#/core/infra/action-result";
import { InlineRowField } from "#/core/infra/component/inline-row";
import { useInlineRow } from "#/core/infra/component/use-inline-row";
import { isWorkspaceFeatureAvailable } from "#/core/workspaces/root";
import { makeLeafErrorBoundary } from "#/core/infra/component/error-boundary";
import { GlobalError } from "#/core/infra/component/errors";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import { PeriodSelect } from "#/core/common/component/period-select";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
import { SectionCard } from "#/core/infra/component/section-card";
import { handleActionApiError } from "#/core/infra/errors.server";
import {
  SchedulingParamsFormFields,
  noSchedulingParamsUpdateArgs,
  schedulingParamsUpdateArgs,
} from "#/core/common/scheduling-params-form";
import { SchedulingParamsBlock } from "#/core/common/component/scheduling-params-block";
import { useLoaderDataSafeForAnimation } from "#/core/infra/component/use-loader-data-for-animation";
import { standardShouldRevalidate } from "#/core/infra/should-revalidate";
import { getLoggedInApiClient } from "#/core/infra/api-clients.server";

// Each row of the inline editor (ADR 0029), through the settings' update,
// which makes the cleanup tasks again there and then: there is no Sync.
const RowFormSchema = z.discriminatedUnion("row", [
  z.object({
    row: z.literal("period"),
    generationPeriod: z.nativeEnum(RecurringTaskPeriod),
  }),
  z.object({ row: z.literal("calendar"), ...SchedulingParamsFormFields }),
]);

const ParamsSchema = z.object({});

// How long typing must stop for before what is typed is saved.
const TYPING_SAVE_AFTER_MS = 600;

const SETTINGS = "/app/workspace/apps/working-mem/settings";

export const handle = {
  displayType: DisplayType.LEAF,
  label: "Settings",
};

export async function loader({ request }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);

  const response = await apiClient.workingMem.workingMemLoadSettings({});

  return {
    generationPeriod: response.generation_period,
    cleanupTaskSchedulingParams: response.cleanup_task_scheduling_params,
    cleanUpInboxTasks: response.clean_up_inbox_tasks,
  };
}

export async function action({ request }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const form = await parseForm(request, RowFormSchema);

  try {
    await apiClient.workingMem.workingMemUpdateSettings(
      form.row === "period"
        ? {
            generation_period: {
              should_change: true,
              value: form.generationPeriod,
            },
            ...noSchedulingParamsUpdateArgs(),
          }
        : {
            generation_period: { should_change: false },
            ...schedulingParamsUpdateArgs(form),
          },
    );
    // Stays on the page, which loads again with the tasks made.
    return noErrorNoData();
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export default function WorkingMemSettings() {
  const navigation = useNavigation();
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const actionData = useActionData<typeof action>();
  const topLevelInfo = useContext(TopLevelInfoContext);

  const inputsEnabled = navigation.state === "idle";

  const sortedCleanupTasks = sortInboxTasksNaturally(
    loaderData.cleanUpInboxTasks,
    {
      dueDateAscending: false,
    },
  );

  const markCard = useMarkInboxTask();

  const period = useInlineRow({
    action: SETTINGS,
    row: "period",
    saved: loaderData.generationPeriod,
    toFields: (value: RecurringTaskPeriod) => ({ generationPeriod: value }),
  });
  const calendar = useInlineRow({
    action: SETTINGS,
    row: "calendar",
    saved: loaderData.cleanupTaskSchedulingParams,
    toFields: (value: SchedulingParams) => ({
      schedulability: value.schedulability,
      schedulingEventDurationMins: String(value.event_duration_mins ?? ""),
      schedulingEventCount: String(value.event_count ?? ""),
    }),
  });

  return (
    <EntityPanel
      kind="leaf"
      key="working-mem/settings"
      fakeKey={"working-mem/settings"}
      returnLocation="/app/workspace/apps/working-mem"
      inputsEnabled={inputsEnabled}
    >
      <GlobalError actionResult={actionData} />

      <SectionCard title="Settings">
        <InlineRowField id="period" label="Generation Period" row={period}>
          <PeriodSelect
            labelId="generationPeriod"
            label="Generation Period"
            name="generationPeriod"
            inputsEnabled={inputsEnabled}
            value={period.value}
            allowedValues={[
              RecurringTaskPeriod.DAILY,
              RecurringTaskPeriod.WEEKLY,
            ]}
            onChange={(value) => period.commit(value as RecurringTaskPeriod)}
          />
        </InlineRowField>

        {isWorkspaceFeatureAvailable(
          topLevelInfo.workspace,
          WorkspaceFeature.SCHEDULE,
        ) && (
          <InlineRowField id="calendar" label="Calendar" row={calendar}>
            <SchedulingParamsBlock
              hideLabel
              inputsEnabled={inputsEnabled}
              schedulingParams={calendar.value}
              difficulty={WORKING_MEM_CLEANUP_TASK_DIFFICULTY}
              onChange={(value) =>
                calendar.commit(
                  {
                    schedulability: value.schedulability,
                    event_duration_mins: value.eventDurationMins,
                    event_count: value.eventCount,
                  },
                  TYPING_SAVE_AFTER_MS,
                )
              }
            />
          </InlineRowField>
        )}
      </SectionCard>

      <SectionCard lends={false} title="Cleanup Tasks">
        <InboxTaskStack
          topLevelInfo={topLevelInfo}
          showOptions={{
            showStatus: true,
            showDueDate: true,
            showHandleMarkDone: true,
            showHandleMarkNotDone: true,
          }}
          inboxTasks={sortedCleanupTasks}
          onCardMarkDone={(it) => markCard(it, InboxTaskStatus.DONE)}
          onCardMarkNotDone={(it) => markCard(it, InboxTaskStatus.NOT_DONE)}
        />
      </SectionCard>
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  "/app/workspace/apps/working-mem",
  ParamsSchema,
  {
    notFound: () => `Could not find the working memory settings!`,
    error: () =>
      `There was an error loading the working memory settings! Please try again!`,
  },
);
