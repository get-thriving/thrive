import {
  RecurringTaskPeriod,
  Difficulty,
  Eisen,
  WorkspaceFeature,
  JournalGenerationApproach,
} from "@jupiter/webapi-client";
import { z } from "zod";
import {
  ActionFunctionArgs,
  LoaderFunctionArgs,
  redirect,
  ShouldRevalidateFunction,
  useActionData,
  useNavigation,
} from "react-router";
import { CheckboxAsString, parseForm } from "zodix";
import { useContext, useEffect, useState } from "react";
import {
  Stack,
  FormControl,
  FormControlLabel,
  FormLabel,
  InputLabel,
  OutlinedInput,
  Divider,
  Switch,
  Typography,
  ToggleButtonGroup,
  ToggleButton,
} from "@mui/material";

import { periodName } from "#/core/common/recurring-task-period";
import { isWorkspaceFeatureAvailable } from "#/core/workspaces/root";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import { FieldError, GlobalError } from "#/core/infra/component/errors";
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
import {
  selectZod,
  fixSelectOutputToEnumStrict,
} from "#/core/common/select-form";
import { handleActionApiError } from "#/core/infra/errors.server";
import {
  SchedulingParamsFormFields,
  schedulingParamsUpdateArgs,
} from "#/core/common/scheduling-params-form";
import { SchedulingParamsBlock } from "#/core/common/component/scheduling-params-block";
import { useLoaderDataSafeForAnimation } from "#/core/infra/component/use-loader-data-for-animation";
import { standardShouldRevalidate } from "#/core/infra/should-revalidate";
import { getLoggedInApiClient } from "#/core/infra/api-clients.server";

const ParamsSchema = z.object({});

const UpdateFormSchema = z.discriminatedUnion("intent", [
  z.object({
    intent: z.literal("update"),
    periods: selectZod(z.nativeEnum(RecurringTaskPeriod)),
    generationApproach: z.nativeEnum(JournalGenerationApproach),
    generationInAdvanceDaysForDaily: z.coerce.number().optional(),
    generationInAdvanceDaysForWeekly: z.coerce.number().optional(),
    generationInAdvanceDaysForMonthly: z.coerce.number().optional(),
    generationInAdvanceDaysForQuarterly: z.coerce.number().optional(),
    generationInAdvanceDaysForYearly: z.coerce.number().optional(),
    writingTaskEisen: z.nativeEnum(Eisen).optional(),
    writingTaskDifficulty: z.nativeEnum(Difficulty).optional(),
    includeAspectsInNote: CheckboxAsString,
    includeGoalsInNote: CheckboxAsString,
    ...SchedulingParamsFormFields,
  }),
  z.object({
    intent: z.literal("regen"),
  }),
]);

export const handle = {
  displayType: DisplayType.BRANCH,
  label: "Settings",
};

export async function loader({ request }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);

  const journalSettingsResponse = await apiClient.journals.journalLoadSettings(
    {},
  );

  return {
    periods: journalSettingsResponse.periods,
    generationApproach: journalSettingsResponse.generation_approach,
    generationInAdvanceDays: journalSettingsResponse.generation_in_advance_days,
    writingTaskGenParams: journalSettingsResponse.writing_task_gen_params,
    writingTaskSchedulingParams:
      journalSettingsResponse.writing_task_scheduling_params,
    includeAspectsInNote: journalSettingsResponse.include_aspects_in_note,
    includeGoalsInNote: journalSettingsResponse.include_goals_in_note,
    writingTasks: journalSettingsResponse.writing_tasks,
  };
}

export async function action({ request }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const form = await parseForm(request, UpdateFormSchema);

  try {
    switch (form.intent) {
      case "update": {
        const generationInAdvanceDays: Record<string, number> = {};
        if (form.generationInAdvanceDaysForDaily !== undefined) {
          generationInAdvanceDays[RecurringTaskPeriod.DAILY] =
            form.generationInAdvanceDaysForDaily;
        }
        if (form.generationInAdvanceDaysForWeekly !== undefined) {
          generationInAdvanceDays[RecurringTaskPeriod.WEEKLY] =
            form.generationInAdvanceDaysForWeekly;
        }
        if (form.generationInAdvanceDaysForMonthly !== undefined) {
          generationInAdvanceDays[RecurringTaskPeriod.MONTHLY] =
            form.generationInAdvanceDaysForMonthly;
        }
        if (form.generationInAdvanceDaysForQuarterly !== undefined) {
          generationInAdvanceDays[RecurringTaskPeriod.QUARTERLY] =
            form.generationInAdvanceDaysForQuarterly;
        }
        if (form.generationInAdvanceDaysForYearly !== undefined) {
          generationInAdvanceDays[RecurringTaskPeriod.YEARLY] =
            form.generationInAdvanceDaysForYearly;
        }

        await apiClient.journals.journalUpdateSettings({
          periods: {
            should_change: true,
            value: fixSelectOutputToEnumStrict<RecurringTaskPeriod>(
              form.periods,
            ),
          },
          generation_approach: {
            should_change: true,
            value: form.generationApproach,
          },
          generation_in_advance_days: {
            should_change: true,
            value: generationInAdvanceDays,
          },
          writing_task_eisen: {
            should_change: true,
            value: form.writingTaskEisen,
          },
          writing_task_difficulty: {
            should_change: true,
            value: form.writingTaskDifficulty,
          },
          include_aspects_in_note: {
            should_change: true,
            value: form.includeAspectsInNote,
          },
          include_goals_in_note: {
            should_change: true,
            value: form.includeGoalsInNote,
          },
          ...schedulingParamsUpdateArgs(form),
        });

        return redirect(`/app/workspace/apps/journals/settings`);
      }

      case "regen": {
        await apiClient.journals.journalRegen({});
        return redirect(`/app/workspace/apps/journals/settings`);
      }

      default:
        throw new Response("Bad Intent", { status: 400 });
    }
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export default function JournalsSettings() {
  const navigation = useNavigation();
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const actionData = useActionData<typeof action>();

  const isBigScreen = useBigScreen();

  const topLevelInfo = useContext(TopLevelInfoContext);

  const [periods, setPeriods] = useState<RecurringTaskPeriod[]>(
    loaderData.periods,
  );

  const [approach, setApproach] = useState<JournalGenerationApproach>(
    loaderData.generationApproach,
  );

  const inputsEnabled = navigation.state === "idle";

  useEffect(() => {
    setPeriods(loaderData.periods);
    setApproach(loaderData.generationApproach);
  }, [loaderData]);

  return (
    <EntityPanel
      kind="branch"
      sectionsPanelId="journals-settings"
      key={"journals/settings"}
      returnLocation="/app/workspace/apps/journals"
      inputsEnabled={inputsEnabled}
    >
      <GlobalError actionResult={actionData} />
      {isWorkspaceFeatureAvailable(
        topLevelInfo.workspace,
        WorkspaceFeature.JOURNALS,
      ) && (
        <>
          <StrataSection
            id="journals-settings-properties-section"
            fixed
            title="Properties"
            actions={
              <SectionActions
                id="journals-settings-actions"
                topLevelInfo={topLevelInfo}
                inputsEnabled={inputsEnabled}
                actions={[
                  ActionSingle({
                    id: "journals-settings-save",
                    text: "Save",
                    value: "update",
                    highlight: true,
                  }),
                  ActionSingle({
                    id: "journals-settings-regen",
                    text: "Regen",
                    value: "regen",
                  }),
                ]}
              />
            }
          >
            <Stack direction={isBigScreen ? "row" : "column"} spacing={1.25}>
              <FormControl fullWidth>
                <FormLabel id="periods">Periods You Want To Journal</FormLabel>
                <PeriodSelect
                  labelId="periods"
                  label="Periods"
                  name="periods"
                  multiSelect
                  inputsEnabled={inputsEnabled}
                  value={periods}
                  onChange={(newPeriods) => {
                    setPeriods(newPeriods as RecurringTaskPeriod[]);
                  }}
                />
                <FieldError actionResult={actionData} fieldName="/periods" />
              </FormControl>

              <FormControl fullWidth>
                <FormLabel id="generationApproach">
                  Generation Approach
                </FormLabel>
                <ToggleButtonGroup
                  value={approach}
                  exclusive
                  fullWidth
                  onChange={(_, newApproach) =>
                    newApproach !== null && setApproach(newApproach)
                  }
                >
                  <ToggleButton
                    size="small"
                    id="approach-both"
                    disabled={!inputsEnabled}
                    value={JournalGenerationApproach.BOTH_JOURNAL_AND_TASK}
                  >
                    Both Journal and Task
                  </ToggleButton>
                  <ToggleButton
                    size="small"
                    id="approach-journal"
                    disabled={!inputsEnabled}
                    value={JournalGenerationApproach.ONLY_JOURNAL}
                  >
                    Only Journal
                  </ToggleButton>
                  <ToggleButton
                    size="small"
                    id="approach-none"
                    disabled={!inputsEnabled}
                    value={JournalGenerationApproach.NONE}
                  >
                    None
                  </ToggleButton>
                </ToggleButtonGroup>
                <input
                  name="generationApproach"
                  type="hidden"
                  value={approach}
                />
                <FieldError
                  actionResult={actionData}
                  fieldName="/generation_approach"
                />
              </FormControl>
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
                  <FormControl fullWidth>
                    <FormControlLabel
                      control={
                        <Switch
                          name="includeAspectsInNote"
                          readOnly={!inputsEnabled}
                          disabled={!inputsEnabled}
                          defaultChecked={loaderData.includeAspectsInNote}
                        />
                      }
                      label="Include Aspects Of The Life Plan (Monthly And Up)"
                    />
                    <FieldError
                      actionResult={actionData}
                      fieldName="/include_aspects_in_note"
                    />
                  </FormControl>

                  <FormControl fullWidth>
                    <FormControlLabel
                      control={
                        <Switch
                          name="includeGoalsInNote"
                          readOnly={!inputsEnabled}
                          disabled={!inputsEnabled}
                          defaultChecked={loaderData.includeGoalsInNote}
                        />
                      }
                      label="Include Goals Of The Life Plan (Quarterly And Up)"
                    />
                    <FieldError
                      actionResult={actionData}
                      fieldName="/include_goals_in_note"
                    />
                  </FormControl>
                </Stack>
              </>
            )}

            {approach === JournalGenerationApproach.BOTH_JOURNAL_AND_TASK && (
              <>
                <Divider>
                  <Typography variant="h6">Writing Task Properties</Typography>
                </Divider>

                <Stack
                  direction={isBigScreen ? "row" : "column"}
                  spacing={1.25}
                >
                  <FormControl fullWidth sx={{ alignSelf: "flex-end" }}>
                    <FormLabel id="writingTaskEisen">
                      Writing Task Eisen
                    </FormLabel>
                    <EisenhowerSelect
                      name="writingTaskEisen"
                      inputsEnabled={inputsEnabled}
                      defaultValue={
                        loaderData.writingTaskGenParams?.eisen ??
                        Eisen.IMPORTANT
                      }
                    />
                    <FieldError
                      actionResult={actionData}
                      fieldName="/writing_task_eisen"
                    />
                  </FormControl>

                  <FormControl fullWidth sx={{ alignSelf: "flex-end" }}>
                    <FormLabel id="writingTaskDifficulty">
                      Writing Task Difficulty
                    </FormLabel>
                    <DifficultySelect
                      name="writingTaskDifficulty"
                      inputsEnabled={inputsEnabled}
                      defaultValue={
                        loaderData.writingTaskGenParams?.difficulty ??
                        Difficulty.EASY
                      }
                    />
                    <FieldError
                      actionResult={actionData}
                      fieldName="/writing_task_difficulty"
                    />
                  </FormControl>
                </Stack>

                <SchedulingParamsBlock
                  inputsEnabled={inputsEnabled}
                  schedulingParams={loaderData.writingTaskSchedulingParams}
                  actionData={actionData}
                />
              </>
            )}

            {(approach === JournalGenerationApproach.BOTH_JOURNAL_AND_TASK ||
              approach === JournalGenerationApproach.ONLY_JOURNAL) && (
              <>
                <Divider>
                  <Typography variant="h6">
                    Days To Generate In Advance
                  </Typography>
                </Divider>

                <Stack
                  direction={isBigScreen ? "row" : "column"}
                  spacing={1.25}
                >
                  {Object.values(RecurringTaskPeriod).map((period) => {
                    if (!periods.includes(period)) {
                      return null;
                    }

                    return (
                      <FormControl fullWidth key={period}>
                        <InputLabel
                          htmlFor={`${`generationInAdvanceDaysFor${period.charAt(0).toUpperCase() + period.slice(1)}`}-input`}
                          id={`generationInAdvanceDaysFor${period.charAt(0).toUpperCase() + period.slice(1)}`}
                        >
                          For {periodName(period)}
                        </InputLabel>
                        <OutlinedInput
                          id={`${`generationInAdvanceDaysFor${period.charAt(0).toUpperCase() + period.slice(1)}`}-input`}
                          name={`generationInAdvanceDaysFor${period.charAt(0).toUpperCase() + period.slice(1)}`}
                          label={`For ${periodName(period)}`}
                          disabled={!inputsEnabled}
                          defaultValue={
                            loaderData.generationInAdvanceDays[period] ?? 1
                          }
                        />
                        <FieldError
                          actionResult={actionData}
                          fieldName={`/generation_in_advance_days`}
                        />
                      </FormControl>
                    );
                  })}
                </Stack>
              </>
            )}
          </StrataSection>

          <StrataSection
            id="journals-generated-writing-tasks-section"
            title="Generated Writing Tasks"
            summary={`${loaderData.writingTasks.length}`}
            items={loaderData.writingTasks.length}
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
              inboxTasks={loaderData.writingTasks}
            />
          </StrataSection>
        </>
      )}
    </EntityPanel>
  );
}

export const ErrorBoundary = makeBranchErrorBoundary(
  "/app/workspace/apps/journals",
  ParamsSchema,
  {
    notFound: () => `Could not find the journals settings!`,
    error: () =>
      `There was an error loading the journals settings! Please try again!`,
  },
);
