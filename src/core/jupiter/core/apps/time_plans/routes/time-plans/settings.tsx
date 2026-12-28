import {
  RecurringTaskPeriod,
  WorkspaceFeature,
  TimePlanGenerationApproach,
} from "@jupiter/webapi-client";
import { z } from "zod";
import {
  ActionFunctionArgs,
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
  useActionData,
  useNavigation,
} from "react-router";
import { parseForm } from "zodix";
import { useContext } from "react";
import {
  Stack,
  FormControl,
  FormControlLabel,
  InputLabel,
  OutlinedInput,
  Divider,
  Switch,
  Typography,
} from "@mui/material";

import { periodName } from "#/core/common/recurring-task-period";
import {
  DEFAULT_DAYS_IN_ADVANCE,
  TimePlanSettingsRowFormSchema,
  daysInAdvanceProblem,
  timePlanSettingsRowFields,
  timePlanSettingsRowUpdateArgs,
  timePlanSettingsValues,
} from "#/core/apps/time_plans/settings-rows";
import { noErrorNoData } from "#/core/infra/action-result";
import { InlineRowField } from "#/core/infra/component/inline-row";
import { useInlineRow } from "#/core/infra/component/use-inline-row";
import { TimePlanGenerationApproachSelect } from "#/core/apps/time_plans/component/generation-approach-select";
import { isWorkspaceFeatureAvailable } from "#/core/workspaces/root";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import { GlobalError } from "#/core/infra/component/errors";
import { makeBranchErrorBoundary } from "#/core/infra/component/error-boundary";
import { PeriodSelect } from "#/core/common/component/period-select";
import { EisenhowerSelect } from "#/core/common/component/eisenhower-select";
import { DifficultySelect } from "#/core/common/component/difficulty-select";
import { useBigScreen } from "#/core/infra/component/use-big-screen";
import { StrataSection } from "#/core/infra/component/strata-section";
import {
  ActionSingle,
  SectionActions,
} from "#/core/infra/component/section-actions";
import { InboxTaskStack } from "#/core/common/sub/inbox_tasks/component/stack";
import { handleActionApiError } from "#/core/infra/errors.server";
import { SchedulingParamsBlock } from "#/core/common/component/scheduling-params-block";
import { useLoaderDataSafeForAnimation } from "#/core/infra/component/use-loader-data-for-animation";
import { standardShouldRevalidate } from "#/core/infra/should-revalidate";
import { getLoggedInApiClient } from "#/core/infra/api-clients.server";

const ParamsSchema = z.object({});

const SETTINGS = "/app/workspace/apps/time-plans/settings";

// How long typing must stop for before what is typed is saved.
const TYPING_SAVE_AFTER_MS = 600;

const IntentSchema = z.object({ intent: z.enum(["row", "regen"]) });

export const handle = {
  displayType: DisplayType.BRANCH,
  label: "Settings",
};

export async function loader({ request }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);

  const timePlanSettingsResponse =
    await apiClient.timePlans.timePlanLoadSettings({});

  return {
    settings: timePlanSettingsResponse,
    planningTasks: timePlanSettingsResponse.planning_tasks,
  };
}

export async function action({ request }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { intent } = await parseForm(request.clone(), IntentSchema);

  try {
    if (intent === "regen") {
      await apiClient.timePlans.timePlanRegen({});
      return noErrorNoData();
    }

    // A row (ADR 0029), through the settings' update, which makes the
    // time plans and their tasks there and then.
    const form = await parseForm(request, TimePlanSettingsRowFormSchema);
    const current = await apiClient.timePlans.timePlanLoadSettings({});
    await apiClient.timePlans.timePlanUpdateSettings(
      timePlanSettingsRowUpdateArgs(current, form),
    );
    return noErrorNoData();
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export default function TimePlansSettings() {
  const navigation = useNavigation();
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const actionData = useActionData<typeof action>();

  const isBigScreen = useBigScreen();

  const topLevelInfo = useContext(TopLevelInfoContext);

  const inputsEnabled = navigation.state === "idle";
  const saved = timePlanSettingsValues(loaderData.settings);

  const fields = timePlanSettingsRowFields;
  const periods = useInlineRow({
    action: SETTINGS,
    row: "periods",
    saved: saved.periods,
    toFields: fields.periods,
  });
  const approach = useInlineRow({
    action: SETTINGS,
    row: "approach",
    saved: saved.approach,
    toFields: fields.approach,
  });
  const aspects = useInlineRow({
    action: SETTINGS,
    row: "aspects",
    saved: saved.aspects,
    toFields: fields.aspects,
  });
  const goals = useInlineRow({
    action: SETTINGS,
    row: "goals",
    saved: saved.goals,
    toFields: fields.goals,
  });
  const eisen = useInlineRow({
    action: SETTINGS,
    row: "eisen",
    saved: saved.eisen,
    toFields: fields.eisen,
  });
  const difficulty = useInlineRow({
    action: SETTINGS,
    row: "difficulty",
    saved: saved.difficulty,
    toFields: fields.difficulty,
  });
  const calendar = useInlineRow({
    action: SETTINGS,
    row: "calendar",
    saved: saved.calendar,
    toFields: fields.calendar,
  });
  const daysInAdvance = useInlineRow({
    action: SETTINGS,
    row: "days-in-advance",
    saved: saved.daysInAdvance,
    toFields: fields.daysInAdvance,
    validate: daysInAdvanceProblem,
  });

  return (
    <EntityPanel
      kind="branch"
      sectionsPanelId="time-plans-settings"
      key={"time-plans/settings"}
      returnLocation="/app/workspace/apps/time-plans"
      inputsEnabled={inputsEnabled}
    >
      <GlobalError actionResult={actionData} />
      {isWorkspaceFeatureAvailable(
        topLevelInfo.workspace,
        WorkspaceFeature.TIME_PLANS,
      ) && (
        <>
          <StrataSection
            id="time-plans-settings-properties-section"
            fixed
            title="Properties"
            actions={
              <SectionActions
                id="time-plans-settings-actions"
                topLevelInfo={topLevelInfo}
                inputsEnabled={inputsEnabled}
                actions={[
                  ActionSingle({
                    id: "time-plans-settings-regen",
                    text: "Regen",
                    value: "regen",
                  }),
                ]}
              />
            }
          >
            <Stack direction={isBigScreen ? "row" : "column"} spacing={1.25}>
              <InlineRowField
                id="periods"
                label="Periods You Want To Plan"
                row={periods}
              >
                <PeriodSelect
                  labelId="periods"
                  label="Periods"
                  name="periods"
                  multiSelect
                  inputsEnabled={inputsEnabled}
                  value={periods.value}
                  onChange={(newPeriods) =>
                    periods.commit(newPeriods as RecurringTaskPeriod[])
                  }
                />
              </InlineRowField>

              <InlineRowField
                id="approach"
                label="Generation Approach"
                row={approach}
              >
                <TimePlanGenerationApproachSelect
                  name="generationApproach"
                  inputsEnabled={inputsEnabled}
                  value={approach.value}
                  onChange={(value) => approach.commit(value)}
                />
              </InlineRowField>
            </Stack>

            {isWorkspaceFeatureAvailable(
              topLevelInfo.workspace,
              WorkspaceFeature.LIFE_PLAN,
            ) && (
              <>
                <Divider>
                  <Typography variant="h6">Document Properties</Typography>
                </Divider>

                <Stack
                  direction={isBigScreen ? "row" : "column"}
                  spacing={1.25}
                >
                  <InlineRowField id="aspects" label="Aspects" row={aspects}>
                    <FormControlLabel
                      control={
                        <Switch
                          name="includeAspectsInNote"
                          disabled={!inputsEnabled}
                          checked={aspects.value}
                          onChange={(_, checked) => aspects.commit(checked)}
                        />
                      }
                      label="Include Aspects Of The Life Plan (Monthly And Up)"
                    />
                  </InlineRowField>

                  <InlineRowField id="goals" label="Goals" row={goals}>
                    <FormControlLabel
                      control={
                        <Switch
                          name="includeGoalsInNote"
                          disabled={!inputsEnabled}
                          checked={goals.value}
                          onChange={(_, checked) => goals.commit(checked)}
                        />
                      }
                      label="Include Goals Of The Life Plan (Quarterly And Up)"
                    />
                  </InlineRowField>
                </Stack>
              </>
            )}

            {approach.value ===
              TimePlanGenerationApproach.BOTH_PLAN_AND_TASK && (
              <>
                <Divider>
                  <Typography variant="h6">
                    Planning Inbox Task Properties
                  </Typography>
                </Divider>

                <Stack
                  direction={isBigScreen ? "row" : "column"}
                  spacing={1.25}
                >
                  <InlineRowField
                    id="eisen"
                    label="Planning Task Eisen"
                    row={eisen}
                  >
                    <EisenhowerSelect
                      name="planningTaskEisen"
                      inputsEnabled={inputsEnabled}
                      defaultValue={eisen.value}
                      onChange={(value) => eisen.commit(value)}
                    />
                  </InlineRowField>

                  <InlineRowField
                    id="difficulty"
                    label="Planning Task Difficulty"
                    row={difficulty}
                  >
                    <DifficultySelect
                      name="planningTaskDifficulty"
                      inputsEnabled={inputsEnabled}
                      defaultValue={difficulty.value}
                      onChange={(value) => difficulty.commit(value)}
                    />
                  </InlineRowField>
                </Stack>

                {isWorkspaceFeatureAvailable(
                  topLevelInfo.workspace,
                  WorkspaceFeature.SCHEDULE,
                ) && (
                  <InlineRowField id="calendar" label="Calendar" row={calendar}>
                    <SchedulingParamsBlock
                      hideLabel
                      inputsEnabled={inputsEnabled}
                      schedulingParams={{
                        schedulability: calendar.value.schedulability,
                        event_duration_mins: calendar.value.eventDurationMins,
                        event_count: calendar.value.eventCount,
                      }}
                      difficulty={difficulty.value}
                      onChange={(value) =>
                        calendar.commit(value, TYPING_SAVE_AFTER_MS)
                      }
                    />
                  </InlineRowField>
                )}
              </>
            )}

            {approach.value !== TimePlanGenerationApproach.NONE && (
              <>
                <Divider>
                  <Typography variant="h6">
                    Days To Generate In Advance
                  </Typography>
                </Divider>

                <InlineRowField
                  id="days-in-advance"
                  label="Days In Advance"
                  row={daysInAdvance}
                >
                  <Stack
                    direction={isBigScreen ? "row" : "column"}
                    spacing={1.25}
                  >
                    {Object.values(RecurringTaskPeriod)
                      .filter((period) => periods.value.includes(period))
                      .map((period) => (
                        <FormControl fullWidth key={period}>
                          <InputLabel htmlFor={`days-in-advance-${period}`}>
                            For {periodName(period)}
                          </InputLabel>
                          <OutlinedInput
                            id={`days-in-advance-${period}`}
                            type="number"
                            label={`For ${periodName(period)}`}
                            disabled={!inputsEnabled}
                            value={
                              daysInAdvance.value[period] === null
                                ? ""
                                : (daysInAdvance.value[period] ??
                                  DEFAULT_DAYS_IN_ADVANCE)
                            }
                            onChange={(e) => {
                              const days =
                                e.target.value === ""
                                  ? null
                                  : parseInt(e.target.value, 10);
                              if (
                                days !== null &&
                                (Number.isNaN(days) || days < 0)
                              ) {
                                return;
                              }
                              daysInAdvance.commit(
                                { ...daysInAdvance.value, [period]: days },
                                TYPING_SAVE_AFTER_MS,
                              );
                            }}
                          />
                        </FormControl>
                      ))}
                  </Stack>
                </InlineRowField>
              </>
            )}
          </StrataSection>

          <StrataSection
            id="time-plans-generated-planning-tasks-section"
            title="Generated Planning Tasks"
            summary={`${loaderData.planningTasks.length}`}
            items={loaderData.planningTasks.length}
            split={{ size: 2, grow: true }}
          >
            <InboxTaskStack
              topLevelInfo={topLevelInfo}
              showOptions={{
                showStatus: true,
                showEisen: true,
                showDifficulty: true,
                showDueDate: true,
              }}
              inboxTasks={loaderData.planningTasks}
            />
          </StrataSection>
        </>
      )}
    </EntityPanel>
  );
}

export const ErrorBoundary = makeBranchErrorBoundary(
  "/app/workspace/apps/time-plans",
  ParamsSchema,
  {
    notFound: () => `Could not find the time plans settings!`,
    error: () =>
      `There was an error loading the time plans settings! Please try again!`,
  },
);
