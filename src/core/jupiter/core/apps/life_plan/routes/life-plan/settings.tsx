import {
  LifePlan,
  LifePlanEvalApproach,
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
  Divider,
  FormControl,
  InputLabel,
  OutlinedInput,
  Stack,
  ToggleButton,
  ToggleButtonGroup,
  Typography,
} from "@mui/material";

import { BirthdaySelect } from "#/core/common/component/birthday-select";
import { makeBranchErrorBoundary } from "#/core/infra/component/error-boundary";
import { GlobalError } from "#/core/infra/component/errors";
import {
  ActionSingle,
  SectionActions,
} from "#/core/infra/component/section-actions";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import { SectionCard } from "#/core/infra/component/section-card";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
import { isWorkspaceFeatureAvailable } from "#/core/workspaces/root";
import { BirthYearSelect } from "#/core/common/component/birth-year-select";
import { PeriodSelect } from "#/core/common/component/period-select";
import { periodName } from "#/core/common/recurring-task-period";
import { EisenhowerSelect } from "#/core/common/component/eisenhower-select";
import { DifficultySelect } from "#/core/common/component/difficulty-select";
import { useBigScreen } from "#/core/infra/component/use-big-screen";
import { InboxTaskStack } from "#/core/common/sub/inbox_tasks/component/stack";
import { handleActionApiError } from "#/core/infra/errors.server";
import { SchedulingParamsBlock } from "#/core/common/component/scheduling-params-block";
import { getLoggedInApiClient } from "#/core/infra/api-clients.server";
import { useLoaderDataSafeForAnimation } from "#/core/infra/component/use-loader-data-for-animation";
import { standardShouldRevalidate } from "#/core/infra/should-revalidate";
import type { StrataHandle } from "#/core/infra/strata/strata-handle";
import {
  DEFAULT_DAYS_IN_ADVANCE,
  EVAL_PERIODS,
  EvalSettingsRowFormSchema,
  evalDaysInAdvanceProblem,
  evalPeriodsProblem,
  evalSettingsRowFields,
  evalSettingsRowUpdateArgs,
  evalSettingsValues,
} from "#/core/apps/life_plan/settings-rows";
import { noErrorNoData } from "#/core/infra/action-result";
import { InlineRowField } from "#/core/infra/component/inline-row";
import { useInlineRow } from "#/core/infra/component/use-inline-row";

const ParamsSchema = z.object({});

const SETTINGS = "/app/workspace/apps/life-plan/settings";

// How long typing must stop for before what is typed is saved.
const TYPING_SAVE_AFTER_MS = 600;

const IntentSchema = z.object({ intent: z.enum(["row", "regen"]) });

// The life plan's own rows: when one was born.
const LifePlanRowFormSchema = z.discriminatedUnion("row", [
  z.object({ row: z.literal("birthday"), birthday: z.string() }),
  z.object({
    row: z.literal("birth-year"),
    birthYear: z.coerce.number().int(),
  }),
]);

const LIFE_PLAN_ROWS = new Set(["birthday", "birth-year"]);

export const handle = {
  displayType: DisplayType.BRANCH,
  strata: { size: "M" } satisfies StrataHandle,
  label: "Settings",
};

export async function loader({ request }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const summaryResponse = await apiClient.application.getSummaries({
    include_life_plan: true,
  });

  const evalSettingsResponse =
    await apiClient.lifePlan.lifePlanLoadEvalSettings({});

  return {
    lifePlan: summaryResponse.life_plan as LifePlan,
    evalSettings: evalSettingsResponse,
    evalTasks: evalSettingsResponse.eval_tasks,
  };
}

export async function action({ request }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const posted = await request.clone().formData();
  const { intent } = IntentSchema.parse({ intent: posted.get("intent") });

  try {
    if (intent === "regen") {
      await apiClient.lifePlan.lifePlanRegen({});
      return noErrorNoData();
    }

    // A row (ADR 0029). The eval settings' update makes the eval tasks
    // there and then.
    if (LIFE_PLAN_ROWS.has(String(posted.get("row")))) {
      const form = await parseForm(request, LifePlanRowFormSchema);
      await apiClient.lifePlan.lifePlanUpdate(
        form.row === "birthday"
          ? {
              birthday: { should_change: true, value: form.birthday },
              birth_year: { should_change: false },
            }
          : {
              birthday: { should_change: false },
              birth_year: { should_change: true, value: form.birthYear },
            },
      );
      return noErrorNoData();
    }

    const form = await parseForm(request, EvalSettingsRowFormSchema);
    const current = await apiClient.lifePlan.lifePlanLoadEvalSettings({});
    await apiClient.lifePlan.lifePlanUpdateEvalSettings(
      evalSettingsRowUpdateArgs(current, form),
    );
    return noErrorNoData();
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export default function LifePlanSettings() {
  const navigation = useNavigation();
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const actionData = useActionData<typeof action>();

  const isBigScreen = useBigScreen();
  const topLevelInfo = useContext(TopLevelInfoContext);

  const inputsEnabled = navigation.state === "idle";
  const saved = evalSettingsValues(loaderData.evalSettings);
  const fields = evalSettingsRowFields;

  const birthday = useInlineRow({
    action: SETTINGS,
    row: "birthday",
    saved: loaderData.lifePlan.birthday as string,
    toFields: (value: string) => ({ birthday: value }),
  });
  const birthYear = useInlineRow({
    action: SETTINGS,
    row: "birth-year",
    saved: loaderData.lifePlan.birth_year as number,
    toFields: (value: number) => ({ birthYear: String(value) }),
  });
  const approach = useInlineRow({
    action: SETTINGS,
    row: "eval-approach",
    saved: saved.approach,
    toFields: fields.approach,
  });
  const periods = useInlineRow({
    action: SETTINGS,
    row: "eval-periods",
    saved: saved.periods,
    toFields: fields.periods,
    validate: evalPeriodsProblem,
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
    validate: evalDaysInAdvanceProblem,
  });

  return (
    <EntityPanel
      kind="branch"
      key={"life-plan/settings"}
      returnLocation="/app/workspace/apps/life-plan"
      inputsEnabled={inputsEnabled}
    >
      <GlobalError actionResult={actionData} />
      {isWorkspaceFeatureAvailable(
        topLevelInfo.workspace,
        WorkspaceFeature.LIFE_PLAN,
      ) && (
        <>
          <SectionCard id="life-plan-settings" title="Settings">
            <Stack spacing={1.25} useFlexGap direction="row">
              <InlineRowField id="birthday" label="Birthday" row={birthday}>
                <BirthdaySelect
                  name="birthday"
                  allowNoneBirthday={false}
                  inputsEnabled={inputsEnabled}
                  initialValue={loaderData.lifePlan.birthday}
                  onChange={(value) => value !== "" && birthday.commit(value)}
                />
              </InlineRowField>
              <InlineRowField
                id="birth-year"
                label="Birth Year"
                row={birthYear}
              >
                <FormControl fullWidth>
                  <BirthYearSelect
                    label="Your Birth Year"
                    name="birthYear"
                    inputsEnabled={inputsEnabled}
                    defaultValue={loaderData.lifePlan.birth_year}
                    allowNoneBirthYear={false}
                    onChange={(value) =>
                      value !== null && birthYear.commit(value)
                    }
                  />
                </FormControl>
              </InlineRowField>
            </Stack>
          </SectionCard>

          <SectionCard
            lends={false}
            id="life-plan-eval-settings"
            title="Eval Settings"
            actions={
              <SectionActions
                id="life-plan-eval-settings-actions"
                topLevelInfo={topLevelInfo}
                inputsEnabled={inputsEnabled}
                actions={[
                  ActionSingle({
                    id: "life-plan-eval-settings-regen",
                    text: "Regen",
                    value: "regen",
                  }),
                ]}
              />
            }
          >
            <Stack direction={isBigScreen ? "row" : "column"} spacing={1.25}>
              <InlineRowField
                id="eval-approach"
                label="Generation Approach"
                row={approach}
              >
                <ToggleButtonGroup
                  value={approach.value}
                  exclusive
                  fullWidth
                  onChange={(_, newApproach) =>
                    newApproach !== null && approach.commit(newApproach)
                  }
                >
                  <ToggleButton
                    size="small"
                    id="approach-task"
                    disabled={!inputsEnabled}
                    value={LifePlanEvalApproach.TASK}
                  >
                    Generate Eval Task
                  </ToggleButton>
                  <ToggleButton
                    size="small"
                    id="approach-none"
                    disabled={!inputsEnabled}
                    value={LifePlanEvalApproach.NONE}
                  >
                    None
                  </ToggleButton>
                </ToggleButtonGroup>
              </InlineRowField>

              {approach.value !== LifePlanEvalApproach.NONE && (
                <InlineRowField
                  id="eval-periods"
                  label="Periods You Want To Evaluate"
                  row={periods}
                >
                  <PeriodSelect
                    labelId="evalPeriods"
                    label="Periods"
                    name="evalPeriods"
                    multiSelect
                    inputsEnabled={inputsEnabled}
                    allowedValues={[...EVAL_PERIODS]}
                    value={periods.value}
                    onChange={(newPeriods) =>
                      periods.commit(newPeriods as RecurringTaskPeriod[])
                    }
                  />
                </InlineRowField>
              )}
            </Stack>

            {approach.value === LifePlanEvalApproach.TASK && (
              <Stack direction={isBigScreen ? "row" : "column"} spacing={1.25}>
                <Stack spacing={1.25} sx={{ flex: 1 }}>
                  <Divider>
                    <Typography variant="h6">Eval Task Properties</Typography>
                  </Divider>

                  <InlineRowField
                    id="eisen"
                    label="Eval Task Eisen"
                    row={eisen}
                  >
                    <EisenhowerSelect
                      name="evalTaskEisen"
                      inputsEnabled={inputsEnabled}
                      defaultValue={eisen.value}
                      onChange={(value) => eisen.commit(value)}
                    />
                  </InlineRowField>

                  <InlineRowField
                    id="difficulty"
                    label="Eval Task Difficulty"
                    row={difficulty}
                  >
                    <DifficultySelect
                      name="evalTaskDifficulty"
                      inputsEnabled={inputsEnabled}
                      defaultValue={difficulty.value}
                      onChange={(value) => difficulty.commit(value)}
                    />
                  </InlineRowField>

                  {isWorkspaceFeatureAvailable(
                    topLevelInfo.workspace,
                    WorkspaceFeature.SCHEDULE,
                  ) && (
                    <InlineRowField
                      id="calendar"
                      label="Calendar"
                      row={calendar}
                    >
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
                </Stack>

                <Stack spacing={1.25} sx={{ flex: 1 }}>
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
                    <Stack spacing={1.25}>
                      {EVAL_PERIODS.filter((period) =>
                        periods.value.includes(period),
                      ).map((period) => (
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
                </Stack>
              </Stack>
            )}
          </SectionCard>

          <SectionCard
            lends={false}
            id="life-plan-eval-tasks"
            title="Generated Eval Tasks"
          >
            <InboxTaskStack
              topLevelInfo={topLevelInfo}
              showOptions={{
                showStatus: true,
                showEisen: true,
                showDifficulty: true,
                showDueDate: true,
              }}
              inboxTasks={loaderData.evalTasks}
            />
          </SectionCard>
        </>
      )}
    </EntityPanel>
  );
}

export const ErrorBoundary = makeBranchErrorBoundary(
  "/app/workspace/apps/life-plan",
  ParamsSchema,
  {
    notFound: () => `Could not find the life plan settings!`,
    error: () =>
      `There was an error loading the life plan settings! Please try again!`,
  },
);
