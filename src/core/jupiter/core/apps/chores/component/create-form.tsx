import type {
  AspectSummary,
  ChapterSummary,
  ChoreStack,
  GoalSummary,
  LifePlan,
  MilestoneSummary,
  TimePlan,
} from "@jupiter/webapi-client";
import {
  Difficulty,
  Eisen,
  RecurringTaskPeriod,
  TimePlanActivityFeasability,
  TimePlanActivityKind,
  WorkspaceFeature,
} from "@jupiter/webapi-client";
import {
  Button,
  Collapse,
  FormControl,
  FormControlLabel,
  FormLabel,
  InputLabel,
  OutlinedInput,
  Stack,
  Switch,
  ToggleButton,
  ToggleButtonGroup,
  Typography,
} from "@mui/material";
import { useEffect, useRef, useState } from "react";

import { ChoreStackSelectSingle } from "#/core/apps/chores/component/stack-select-single";
import { lifePlanBirthdayDate } from "#/core/apps/life_plan/root";
import { LifePlanAssociations } from "#/core/apps/life_plan/components/life-plan-associations";
import { TimePlanActivityFeasabilitySelect } from "#/core/apps/time_plans/sub/activity/component/feasability-select";
import { TimePlanActivitKindSelect } from "#/core/apps/time_plans/sub/activity/component/kind-select";
import { aDateToDate } from "#/core/common/adate";
import { IsKeySelect } from "#/core/common/component/is-key-select";
import { RecurringTaskGenParamsBlock } from "#/core/common/component/recurring-task-gen-params-block";
import { periodName } from "#/core/common/recurring-task-period";
import { SchedulingParamsBlock } from "#/core/common/component/scheduling-params-block";
import type { ActionResult } from "#/core/infra/action-result";
import { FieldError, GlobalError } from "#/core/infra/component/errors";
import {
  ActionSingle,
  SectionActions,
} from "#/core/infra/component/section-actions";
import {
  ActionsPosition,
  SectionCard,
} from "#/core/infra/component/section-card";
import {
  CREATE_AND_ANOTHER_INTENT,
  onCreateNameKeyDown,
} from "#/core/infra/create-and-another";
import { useBigScreen } from "#/core/infra/component/use-big-screen";
import type { TopLevelInfo } from "#/core/infra/top-level-context";
import { isWorkspaceFeatureAvailable } from "#/core/workspaces/root";

/** What the form needs loaded before it can show. */
export interface ChoreCreateFormData {
  rootAspect: AspectSummary | null;
  lifePlan: LifePlan | null;
  allAspects: Array<AspectSummary> | null;
  allChapters: Array<ChapterSummary> | null;
  allGoals: Array<GoalSummary> | null;
  allMilestones: Array<MilestoneSummary> | null;
  allStacks: Array<ChoreStack>;
  // The plan the chore is made for, if any: the form asks what kind of
  // activity it is there.
  timePlan: TimePlan | null;
}

export interface ChoreCreateFormProps extends ChoreCreateFormData {
  topLevelInfo: TopLevelInfo;
  inputsEnabled: boolean;
  actionResult: ActionResult<unknown> | undefined;
}

/** The fields shown without opening "More fields". */
const FIELDS_IN_VIEW = ["/name", "/stack_ref_id", "/is_key", "/period"];

/**
 * The form for a new chore, posting "create" or "create and another".
 *
 * It is short (ADR 0029), as a habit's is: the name, stack and key, and the
 * period, which a chore keeps for good; the rest under "More fields".
 */
export function ChoreCreateForm(props: ChoreCreateFormProps) {
  const { topLevelInfo, inputsEnabled, actionResult } = props;
  const isBigScreen = useBigScreen();
  // A field the WebAPI refused, other than those in view, is shown.
  const refusedHiddenField =
    actionResult?.theType === "some-error-no-data" &&
    Object.keys(actionResult.fieldErrors).some(
      (field) => !FIELDS_IN_VIEW.includes(field),
    );
  const [moreFields, setMoreFields] = useState(false);
  const showMoreFields = moreFields || refusedHiddenField;
  // The form is opened to make a chore, and starts at its name.
  const nameRef = useRef<HTMLInputElement>(null);
  useEffect(() => {
    nameRef.current?.focus({ preventScroll: true });
  }, []);
  const prefilled = props.timePlan !== null ? " · In the time plan" : "";

  const birthdayDate = props.lifePlan
    ? lifePlanBirthdayDate(props.lifePlan)
    : null;
  const [selectedAspect, setSelectedAspect] = useState<string>(
    props.rootAspect?.ref_id ?? "",
  );
  const [selectedPeriod, setSelectedPeriod] = useState<RecurringTaskPeriod>(
    RecurringTaskPeriod.DAILY,
  );
  const [selectedDifficulty, setSelectedDifficulty] = useState<Difficulty>(
    Difficulty.EASY,
  );
  const [selectedStackRefId, setSelectedStackRefId] = useState<
    string | undefined
  >(undefined);

  // A stack is of one period: one of another goes when the period changes.
  const changePeriod = (period: RecurringTaskPeriod) => {
    setSelectedPeriod(period);
    const selectedStack = props.allStacks.find(
      (stack) => stack.ref_id === selectedStackRefId,
    );
    if (selectedStack && selectedStack.period !== period) {
      setSelectedStackRefId(undefined);
    }
  };

  return (
    <>
      <GlobalError actionResult={actionResult} />
      <SectionCard
        title="New Chore"
        actionsPosition={ActionsPosition.BELOW}
        actions={
          <SectionActions
            id="chore-create"
            topLevelInfo={topLevelInfo}
            inputsEnabled={inputsEnabled}
            actions={[
              ActionSingle({
                id: "chore-create",
                text: "Create",
                value: "create",
                highlight: true,
              }),
              ActionSingle({
                id: "chore-create-and-another",
                text: "Create & Another",
                value: CREATE_AND_ANOTHER_INTENT,
              }),
            ]}
          />
        }
      >
        <Stack
          direction="row"
          useFlexGap
          spacing={1}
          sx={{ flexWrap: "nowrap" }}
        >
          <FormControl sx={{ flex: "1 1 0", minWidth: 0 }}>
            <InputLabel htmlFor="name-input" id="name">
              Name
            </InputLabel>
            <OutlinedInput
              id="name-input"
              label="Name"
              name="name"
              inputRef={nameRef}
              readOnly={!inputsEnabled}
              disabled={!inputsEnabled}
              defaultValue={""}
              onKeyDown={onCreateNameKeyDown}
            />
            <FieldError actionResult={actionResult} fieldName="/name" />
          </FormControl>

          <FormControl
            sx={{ flex: "0 1 10rem", minWidth: 0, maxWidth: "10rem" }}
          >
            <ChoreStackSelectSingle
              name="stack"
              label="Stack"
              allowNone
              allStacks={props.allStacks.filter(
                (stack) => stack.period === selectedPeriod,
              )}
              value={selectedStackRefId}
              inputsEnabled={inputsEnabled}
              onChange={(value) => setSelectedStackRefId(value)}
            />
            <FieldError actionResult={actionResult} fieldName="/stack_ref_id" />
          </FormControl>

          <FormControl sx={{ flex: "0 0 auto" }}>
            <IsKeySelect
              name="isKey"
              defaultValue={false}
              inputsEnabled={inputsEnabled}
            />
            <FieldError actionResult={actionResult} fieldName="/is_key" />
          </FormControl>
        </Stack>

        <FormControl fullWidth>
          <FormLabel id="chore-create-period">Period</FormLabel>
          {/* Posted by the block below: a chore keeps its period for good. */}
          <ToggleButtonGroup
            value={selectedPeriod}
            exclusive
            fullWidth
            size="small"
            aria-labelledby="chore-create-period"
            onChange={(_, period: RecurringTaskPeriod | null) => {
              if (period !== null) {
                changePeriod(period);
              }
            }}
          >
            {Object.values(RecurringTaskPeriod).map((period) => (
              <ToggleButton
                key={period}
                value={period}
                disabled={!inputsEnabled}
              >
                {periodName(period, isBigScreen)}
              </ToggleButton>
            ))}
          </ToggleButtonGroup>
          <FieldError actionResult={actionResult} fieldName="/period" />
        </FormControl>

        <Stack direction="row" spacing={1} sx={{ alignItems: "center" }}>
          <Typography
            variant="caption"
            color="text.secondary"
            sx={{ flexGrow: 1 }}
          >
            ↵ creates and starts the next · ⌘↵ creates and opens{prefilled}
          </Typography>
          <Button
            size="small"
            aria-expanded={showMoreFields}
            aria-controls="chore-create-more-fields"
            onClick={() => setMoreFields(!showMoreFields)}
          >
            {showMoreFields ? "Fewer fields" : "More fields"}
          </Button>
        </Stack>

        {/* Kept in the page when closed, so what they hold is posted. */}
        <Collapse in={showMoreFields} id="chore-create-more-fields">
          <Stack spacing={2} useFlexGap>
            {birthdayDate !== null &&
              isWorkspaceFeatureAvailable(
                topLevelInfo.workspace,
                WorkspaceFeature.LIFE_PLAN,
              ) && (
                <FormControl fullWidth>
                  <LifePlanAssociations
                    inputsEnabled={inputsEnabled}
                    allAspects={props.allAspects ?? []}
                    aspectValue={selectedAspect}
                    onAspectChange={setSelectedAspect}
                    allChapters={props.allChapters ?? []}
                    allGoals={props.allGoals ?? []}
                    birthday={birthdayDate}
                    today={aDateToDate(topLevelInfo.today)}
                    allMilestones={props.allMilestones ?? []}
                  />
                  <FieldError
                    actionResult={actionResult}
                    fieldName="/aspect_ref_id"
                  />
                  <FieldError
                    actionResult={actionResult}
                    fieldName="/chapter_ref_id"
                  />
                  <FieldError
                    actionResult={actionResult}
                    fieldName="/goal_ref_id"
                  />
                </FormControl>
              )}

            <RecurringTaskGenParamsBlock
              inputsEnabled={inputsEnabled}
              allowSkipRule
              period={selectedPeriod}
              hidePeriod
              eisen={Eisen.REGULAR}
              difficulty={selectedDifficulty}
              onChangeDifficulty={setSelectedDifficulty}
              actionableFromDay={null}
              actionableFromMonth={null}
              dueAtDay={null}
              dueAtMonth={null}
              skipRule={null}
              actionData={actionResult}
            />

            <SchedulingParamsBlock
              inputsEnabled={inputsEnabled}
              difficulty={selectedDifficulty}
              actionData={actionResult}
            />

            <FormControl fullWidth>
              <FormControlLabel
                control={
                  <Switch
                    name="mustDo"
                    readOnly={!inputsEnabled}
                    disabled={!inputsEnabled}
                  />
                }
                label="Must Do In Vacation"
              />
              <FieldError actionResult={actionResult} fieldName="/must_do" />
            </FormControl>

            <FormControl fullWidth>
              <InputLabel htmlFor="startAtDate-input" id="startAtDate" shrink>
                Start At Date [Optional]
              </InputLabel>
              <OutlinedInput
                id="startAtDate-input"
                type="date"
                notched
                label="Start At Date [Optional]"
                name="startAtDate"
                readOnly={!inputsEnabled}
                disabled={!inputsEnabled}
              />
              <FieldError
                actionResult={actionResult}
                fieldName="/start_at_date"
              />
            </FormControl>

            <FormControl fullWidth>
              <InputLabel htmlFor="endAtDate-input" id="endAtDate" shrink>
                End At Date [Optional]
              </InputLabel>
              <OutlinedInput
                id="endAtDate-input"
                type="date"
                notched
                label="End At Date [Optional]"
                name="endAtDate"
                readOnly={!inputsEnabled}
                disabled={!inputsEnabled}
              />
              <FieldError
                actionResult={actionResult}
                fieldName="/end_at_date"
              />
            </FormControl>

            {props.timePlan !== null && (
              <Stack direction="row" useFlexGap spacing={1.25}>
                <FormControl fullWidth>
                  <InputLabel id="timePlanActivityKind">
                    Activity Kind
                  </InputLabel>
                  <TimePlanActivitKindSelect
                    labelId="timePlanActivityKind"
                    name="timePlanActivityKind"
                    defaultValue={TimePlanActivityKind.FINISH}
                    inputsEnabled={inputsEnabled}
                  />
                  <FieldError
                    actionResult={actionResult}
                    fieldName="/time_plan_activity_kind"
                  />
                </FormControl>

                <FormControl fullWidth>
                  <InputLabel id="timePlanActivityFeasability">
                    Activity Feasability
                  </InputLabel>
                  <TimePlanActivityFeasabilitySelect
                    labelId="timePlanActivityFeasability"
                    name="timePlanActivityFeasability"
                    defaultValue={TimePlanActivityFeasability.NICE_TO_HAVE}
                    inputsEnabled={inputsEnabled}
                  />
                  <FieldError
                    actionResult={actionResult}
                    fieldName="/time_plan_activity_feasability"
                  />
                </FormControl>
              </Stack>
            )}
          </Stack>
        </Collapse>
      </SectionCard>
    </>
  );
}
