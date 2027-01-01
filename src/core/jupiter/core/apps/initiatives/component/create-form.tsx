import type {
  AspectSummary,
  ChapterSummary,
  GoalSummary,
  LifePlan,
  MilestoneSummary,
} from "@jupiter/webapi-client";
import { WorkspaceFeature } from "@jupiter/webapi-client";
import {
  FormControl,
  FormLabel,
  InputLabel,
  OutlinedInput,
  Stack,
  Typography,
} from "@mui/material";
import { useEffect, useRef, useState } from "react";

import { InitiativeDateInput } from "#/core/apps/initiatives/component/date-input";
import {
  initiativeDateYear,
  initiativeMonth,
  initiativeMonthOf,
} from "#/core/apps/initiatives/initiative-date";
import { initiativeDatesProblem } from "#/core/apps/initiatives/inline-rows";
import type { InitiativePlace } from "#/core/apps/initiatives/new-initiative";
import { LifePlanAssociations } from "#/core/apps/life_plan/components/life-plan-associations";
import { lifePlanBirthdayDate } from "#/core/apps/life_plan/root";
import { aDateToDate } from "#/core/common/adate";
import { IsKeySelect } from "#/core/common/component/is-key-select";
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
import type { TopLevelInfo } from "#/core/infra/top-level-context";
import { isWorkspaceFeatureAvailable } from "#/core/workspaces/root";

/** What the form needs loaded before it can show. */
export interface InitiativeCreateFormData {
  /** Where it goes in the life plan, when it is made from there. */
  place: InitiativePlace | null;
  rootAspect: AspectSummary | null;
  lifePlan: LifePlan | null;
  allAspects: Array<AspectSummary> | null;
  allChapters: Array<ChapterSummary> | null;
  allGoals: Array<GoalSummary> | null;
  allMilestones: Array<MilestoneSummary> | null;
}

export interface InitiativeCreateFormProps extends InitiativeCreateFormData {
  topLevelInfo: TopLevelInfo;
  inputsEnabled: boolean;
  actionResult: ActionResult<unknown> | undefined;
}

/**
 * The form for a new initiative, posting "create" or "create and another". All of it
 * shows: the dates always matter, and there is little else (ADR 0029).
 */
export function InitiativeCreateForm(props: InitiativeCreateFormProps) {
  const { topLevelInfo, inputsEnabled, actionResult } = props;
  const nameRef = useRef<HTMLInputElement>(null);
  useEffect(() => {
    nameRef.current?.focus({ preventScroll: true });
  }, []);
  // From this month to the end of the year, to begin with.
  const [dates, setDates] = useState(() => {
    const start = initiativeMonthOf(topLevelInfo.today);
    return { start, end: initiativeMonth(initiativeDateYear(start), 12) };
  });
  const datesProblem = initiativeDatesProblem(dates);

  return (
    <>
      <GlobalError actionResult={actionResult} />
      <SectionCard
        title="New Initiative"
        actionsPosition={ActionsPosition.BELOW}
        actions={
          <SectionActions
            id="initiative-create"
            topLevelInfo={topLevelInfo}
            inputsEnabled={inputsEnabled && datesProblem === null}
            actions={[
              ActionSingle({
                id: "initiative-create",
                text: "Create",
                value: "create",
                highlight: true,
              }),
              ActionSingle({
                id: "initiative-create-and-another",
                text: "Create & Another",
                value: CREATE_AND_ANOTHER_INTENT,
              }),
            ]}
          />
        }
      >
        <Stack direction="row" useFlexGap spacing={1}>
          <FormControl fullWidth sx={{ flexGrow: 3 }}>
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
              onKeyDown={onCreateNameKeyDown}
            />
            <FieldError actionResult={actionResult} fieldName="/name" />
          </FormControl>

          <FormControl sx={{ flexGrow: 1 }}>
            <IsKeySelect
              name="isKey"
              defaultValue={false}
              inputsEnabled={inputsEnabled}
            />
            <FieldError actionResult={actionResult} fieldName="/is_key" />
          </FormControl>
        </Stack>

        <FormControl fullWidth>
          <FormLabel id="initiative-dates">Dates</FormLabel>
          <Stack
            direction="row"
            spacing={1}
            useFlexGap
            role="group"
            aria-labelledby="initiative-dates"
          >
            <InitiativeDateInput
              name="startDate"
              label="Starts"
              edge="start"
              value={dates.start}
              inputsEnabled={inputsEnabled}
              onChange={(start) => setDates({ ...dates, start })}
            />
            <InitiativeDateInput
              name="endDate"
              label="Ends"
              edge="end"
              value={dates.end}
              inputsEnabled={inputsEnabled}
              onChange={(end) => setDates({ ...dates, end })}
            />
          </Stack>
          {datesProblem !== null && (
            <Typography role="alert" variant="caption" color="error">
              {datesProblem}
            </Typography>
          )}
          <FieldError actionResult={actionResult} fieldName="/start_date" />
          <FieldError actionResult={actionResult} fieldName="/end_date" />
        </FormControl>

        {props.lifePlan !== null &&
          isWorkspaceFeatureAvailable(
            topLevelInfo.workspace,
            WorkspaceFeature.LIFE_PLAN,
          ) && (
            <FormControl fullWidth>
              <LifePlanAssociations
                inputsEnabled={inputsEnabled}
                allAspects={props.allAspects ?? []}
                aspectDefaultValue={
                  props.place?.aspectRefId ?? props.rootAspect?.ref_id ?? ""
                }
                chapterDefaultValue={props.place?.chapterRefId}
                goalDefaultValue={props.place?.goalRefId}
                allChapters={props.allChapters ?? []}
                allGoals={props.allGoals ?? []}
                birthday={lifePlanBirthdayDate(props.lifePlan)}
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
      </SectionCard>
    </>
  );
}
