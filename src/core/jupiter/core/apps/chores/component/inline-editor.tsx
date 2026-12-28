import type {
  Aspect,
  AspectSummary,
  Chapter,
  ChapterSummary,
  Contact,
  Goal,
  GoalSummary,
  Chore,
  ChoreStack,
  LifePlan,
  Location,
  MilestoneSummary,
  Tag,
  UserLight,
} from "@jupiter/webapi-client";
import {
  NamedEntityTag,
  RecurringTaskPeriod,
  WorkspaceFeature,
} from "@jupiter/webapi-client";
import {
  Box,
  FormControl,
  FormControlLabel,
  FormLabel,
  InputLabel,
  OutlinedInput,
  Stack,
  Switch,
  ToggleButton,
  ToggleButtonGroup,
} from "@mui/material";
import { useMemo, useRef } from "react";
import type { ReactElement } from "react";

import { aDateToDate } from "#/core/common/adate";
import { DifficultySelect } from "#/core/common/component/difficulty-select";
import { EisenhowerSelect } from "#/core/common/component/eisenhower-select";
import { IsKeySelect } from "#/core/common/component/is-key-select";
import { RecurringTaskSkipRuleBlock } from "#/core/common/component/recurring-task-skip-rule-block";
import { RecurringTaskWindowSelect } from "#/core/common/component/recurring-task-window-select";
import { SchedulingParamsBlock } from "#/core/common/component/scheduling-params-block";
import { entityLinkStd } from "#/core/common/entity-link";
import { periodName } from "#/core/common/recurring-task-period";
import { skipRuleProblem } from "#/core/common/recurring-task-skip-rule";
import { ContactsEditor } from "#/core/common/sub/contacts/component/contacts-editor";
import { EntityLocationMapSection } from "#/core/common/sub/locations/component/entity-location-map-section";
import { LocationsEditor } from "#/core/common/sub/locations/component/locations-editor";
import { TagsEditor } from "#/core/common/sub/tags/component/tags-editor";
import { ChoreStackSelectSingle } from "#/core/apps/chores/component/stack-select-single";
import type { ChoreLifePlanValue } from "#/core/apps/chores/inline-rows";
import {
  choreDatesProblem,
  choreNameProblem,
  choreRowFields,
  choreRowValues,
} from "#/core/apps/chores/inline-rows";
import { LifePlanAssociations } from "#/core/apps/life_plan/components/life-plan-associations";
import {
  linkedOnly,
  mergeForeignAspectSummaries,
  mergeForeignChapterSummaries,
  mergeForeignGoalSummaries,
} from "#/core/apps/life_plan/foreign-summaries";
import { lifePlanBirthdayDate } from "#/core/apps/life_plan/root";
import { InlineRowField } from "#/core/infra/component/inline-row";
import { StrataSection } from "#/core/infra/component/strata-section";
import { useBigScreen } from "#/core/infra/component/use-big-screen";
import { useInlineRow } from "#/core/infra/component/use-inline-row";
import type { TopLevelInfo } from "#/core/infra/top-level-context";
import { isWorkspaceFeatureAvailable } from "#/core/workspaces/root";

// How long typing in a box must stop for before what is typed is saved.
const TYPING_SAVE_AFTER_MS = 600;

interface ChoreInlineEditorProps {
  /** The chore's own page, whose action takes the rows. */
  action: string;
  /** The section's title, where the page shows more than this. */
  title?: string;
  /** The section's own actions, such as a link to the entity's page. */
  actions?: ReactElement;
  topLevelInfo: TopLevelInfo;
  lifePlan: LifePlan | null;
  allAspects: AspectSummary[];
  allChapters: ChapterSummary[];
  allGoals: GoalSummary[];
  allMilestones: MilestoneSummary[];
  aspect?: Aspect | null;
  chapter?: Chapter | null;
  goal?: Goal | null;
  allTags: Array<Tag>;
  tags: Array<Tag>;
  allContacts: Array<Contact>;
  contacts: Array<Contact>;
  location?: Location | null;
  inputsEnabled: boolean;
  entityOwner?: UserLight;
  chore: Chore;
  allStacks: ChoreStack[];
}

/**
 * A chore's properties, edited in place (ADR 0029). Each row saves on its own
 * when it changes, and says whether it is saved; there is no Save. A change
 * only changes the chore: its tasks follow it when it is synced.
 */
export function ChoreInlineEditor(props: ChoreInlineEditorProps) {
  const isBigScreen = useBigScreen();
  const saved = choreRowValues(props.chore);
  const period = props.chore.gen_params.period;
  const enabled = props.inputsEnabled;

  const name = useInlineRow({
    action: props.action,
    row: "name",
    saved: saved.name,
    toFields: choreRowFields.name,
    validate: choreNameProblem,
  });
  const key = useInlineRow({
    action: props.action,
    row: "key",
    saved: saved.key,
    toFields: choreRowFields.key,
  });
  const suspended = useInlineRow({
    action: props.action,
    row: "suspended",
    saved: saved.suspended,
    toFields: choreRowFields.suspended,
  });
  const mustDo = useInlineRow({
    action: props.action,
    row: "must-do",
    saved: saved.mustDo,
    toFields: choreRowFields.mustDo,
  });
  const dates = useInlineRow({
    action: props.action,
    row: "dates",
    saved: saved.dates,
    toFields: choreRowFields.dates,
    validate: choreDatesProblem,
  });
  const lifePlan = useInlineRow({
    action: props.action,
    row: "life-plan",
    saved: saved.lifePlan,
    toFields: choreRowFields.lifePlan,
  });
  const stack = useInlineRow({
    action: props.action,
    row: "stack",
    saved: saved.stack,
    toFields: choreRowFields.stack,
  });
  const eisen = useInlineRow({
    action: props.action,
    row: "eisen",
    saved: saved.eisen,
    toFields: choreRowFields.eisen,
  });
  const difficulty = useInlineRow({
    action: props.action,
    row: "difficulty",
    saved: saved.difficulty,
    toFields: choreRowFields.difficulty,
  });
  const taskWindow = useInlineRow({
    action: props.action,
    row: "window",
    saved: saved.window,
    toFields: choreRowFields.window,
  });
  const skipRule = useInlineRow({
    action: props.action,
    row: "skip-rule",
    saved: saved.skipRule,
    toFields: choreRowFields.skipRule,
    validate: skipRuleProblem,
  });
  const calendar = useInlineRow({
    action: props.action,
    row: "calendar",
    saved: saved.calendar,
    toFields: choreRowFields.calendar,
  });

  // The life plan picker reports an aspect change as three changes at once
  // (the aspect, then the chapter and goal it clears): they are put together
  // here, so the row saves them as one.
  const lifePlanValue = useRef<ChoreLifePlanValue>(lifePlan.value);
  lifePlanValue.current = lifePlan.value;
  const changeLifePlan = (patch: Partial<ChoreLifePlanValue>) => {
    lifePlanValue.current = { ...lifePlanValue.current, ...patch };
    lifePlan.commit(lifePlanValue.current);
  };

  // Shared chores may reference life-plan entities from another workspace.
  // Include those for display, but keep associations read-only.
  const lifePlanAssociationsInWorkspace = props.allAspects.some(
    (aspect) => aspect.ref_id === props.chore.aspect_ref_id,
  );
  const allAspects = useMemo(
    () =>
      mergeForeignAspectSummaries(
        props.allAspects,
        linkedOnly(props.aspect, props.chore.aspect_ref_id),
      ),
    [props.allAspects, props.aspect, props.chore.aspect_ref_id],
  );
  const allChapters = useMemo(
    () =>
      mergeForeignChapterSummaries(
        props.allChapters,
        linkedOnly(props.chapter, props.chore.chapter_ref_id),
      ),
    [props.allChapters, props.chapter, props.chore.chapter_ref_id],
  );
  const allGoals = useMemo(
    () =>
      mergeForeignGoalSummaries(
        props.allGoals,
        linkedOnly(props.goal, props.chore.goal_ref_id),
      ),
    [props.allGoals, props.goal, props.chore.goal_ref_id],
  );
  const birthdayDate = props.lifePlan
    ? lifePlanBirthdayDate(props.lifePlan)
    : null;

  const owner = entityLinkStd(NamedEntityTag.CHORE, props.chore.ref_id);
  const stacksOfPeriod = props.allStacks.filter(
    (choreStack) => choreStack.period === period,
  );

  return (
    <>
      <StrataSection
        id="chore-properties-section"
        fixed
        title={props.title ?? "Properties"}
        actions={props.actions}
        // Plain text, like the period: the buttons are in the Sync section.
        summary={
          props.chore.sync_pending_since
            ? `${periodName(period)} · not synced`
            : periodName(period)
        }
      >
        <Stack spacing={1.5} useFlexGap>
          <InlineRowField id="name" label="Name" row={name}>
            <Stack
              direction="row"
              spacing={1}
              useFlexGap
              sx={{ flexWrap: "nowrap" }}
            >
              <OutlinedInput
                id="chore-name-input"
                name="name"
                inputProps={{ "aria-label": "Name" }}
                sx={{ flex: "1 1 0", minWidth: 0 }}
                disabled={!enabled}
                value={name.value}
                onChange={(e) => name.edit(e.target.value)}
                onBlur={() => name.commit()}
                onKeyDown={(e) => {
                  if (e.key === "Enter") {
                    e.preventDefault();
                    name.commit();
                  }
                }}
              />
              <Box sx={{ flex: "0 1 10rem", minWidth: 0, maxWidth: "10rem" }}>
                <InlineRowField id="stack" label="Stack" row={stack} compact>
                  <FormControl fullWidth>
                    <ChoreStackSelectSingle
                      name="stack"
                      label="Stack"
                      allowNone
                      allStacks={stacksOfPeriod}
                      value={stack.value}
                      inputsEnabled={enabled}
                      onChange={(value) => stack.commit(value ?? null)}
                    />
                  </FormControl>
                </InlineRowField>
              </Box>
              <InlineRowField id="key" label="Key" row={key} compact>
                <IsKeySelect
                  name="isKey"
                  value={key.value}
                  inputsEnabled={enabled}
                  onChange={(value) => key.commit(value)}
                />
              </InlineRowField>
            </Stack>
          </InlineRowField>

          <Stack
            direction={isBigScreen ? "row" : "column"}
            useFlexGap
            spacing={1}
          >
            <FormControl fullWidth sx={{ flexGrow: 2, minWidth: 0 }}>
              <TagsEditor
                name="tags"
                aloneOnLine
                allTags={props.allTags}
                linkedTags={props.tags}
                defaultValue={props.tags.map((tag) => tag.ref_id)}
                inputsEnabled={enabled}
                entityOwnerRefId={props.entityOwner?.ref_id}
                owner={owner}
              />
            </FormControl>
            <FormControl fullWidth sx={{ flexGrow: 2, minWidth: 0 }}>
              <ContactsEditor
                name="contacts_names"
                aloneOnLine
                allContacts={props.allContacts}
                linkedContacts={props.contacts}
                defaultValue={props.contacts.map((contact) => contact.ref_id)}
                inputsEnabled={enabled}
                entityOwnerRefId={props.entityOwner?.ref_id}
                owner={owner}
              />
            </FormControl>
            <FormControl fullWidth sx={{ flexGrow: 2, minWidth: 0 }}>
              <LocationsEditor
                name="locations"
                aloneOnLine
                linkedLocation={props.location}
                inputsEnabled={enabled}
                entityOwnerRefId={props.entityOwner?.ref_id}
                owner={owner}
              />
            </FormControl>
          </Stack>

          {isWorkspaceFeatureAvailable(
            props.topLevelInfo.workspace,
            WorkspaceFeature.LIFE_PLAN,
          ) && (
            <InlineRowField id="life-plan" label="Life plan" row={lifePlan}>
              <LifePlanAssociations
                inputsEnabled={enabled && lifePlanAssociationsInWorkspace}
                allAspects={allAspects}
                aspectValue={lifePlan.value.aspect}
                onAspectChange={(aspect) => changeLifePlan({ aspect })}
                allChapters={allChapters}
                chapterValue={lifePlan.value.chapter}
                onChapterChange={(chapter) => changeLifePlan({ chapter })}
                allGoals={allGoals}
                goalValue={lifePlan.value.goal}
                onGoalChange={(goal) => changeLifePlan({ goal })}
                birthday={birthdayDate!}
                today={aDateToDate(props.topLevelInfo.today)}
                allMilestones={props.allMilestones}
              />
            </InlineRowField>
          )}

          <FormControl fullWidth>
            <FormLabel id="chore-period">Period</FormLabel>
            {/* A chore keeps the period it was made with. */}
            <ToggleButtonGroup
              value={period}
              exclusive
              fullWidth
              size="small"
              aria-labelledby="chore-period"
            >
              {Object.values(RecurringTaskPeriod).map((p) => (
                <ToggleButton key={p} value={p} disabled>
                  {periodName(p, isBigScreen)}
                </ToggleButton>
              ))}
            </ToggleButtonGroup>
          </FormControl>

          <InlineRowField id="eisen" label="Eisenhower" row={eisen}>
            <EisenhowerSelect
              name="eisen"
              defaultValue={eisen.value}
              inputsEnabled={enabled}
              onChange={(value) => eisen.commit(value)}
            />
          </InlineRowField>

          <InlineRowField id="difficulty" label="Difficulty" row={difficulty}>
            <DifficultySelect
              name="difficulty"
              defaultValue={difficulty.value}
              inputsEnabled={enabled}
              onChange={(value) => difficulty.commit(value)}
            />
          </InlineRowField>

          {period !== RecurringTaskPeriod.DAILY && (
            <InlineRowField id="window" label="Window" row={taskWindow}>
              <RecurringTaskWindowSelect
                id="chore-window"
                period={period}
                value={taskWindow.value}
                inputsEnabled={enabled}
                onChange={(value) => taskWindow.commit(value)}
              />
            </InlineRowField>
          )}

          <InlineRowField id="skip-rule" label="Skip rule" row={skipRule}>
            <RecurringTaskSkipRuleBlock
              hideLabel
              inputsEnabled={enabled}
              name="skipRule"
              period={period}
              // The saved rule, not the one being typed: the block keeps that
              // itself, and starts again from what it is given.
              skipRule={saved.skipRule}
              onChange={(value, typing) =>
                skipRule.commit(
                  value,
                  typing ? TYPING_SAVE_AFTER_MS : undefined,
                )
              }
            />
          </InlineRowField>

          {isWorkspaceFeatureAvailable(
            props.topLevelInfo.workspace,
            WorkspaceFeature.SCHEDULE,
          ) && (
            <InlineRowField id="calendar" label="Calendar" row={calendar}>
              <SchedulingParamsBlock
                hideLabel
                inputsEnabled={enabled}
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

          <InlineRowField id="must-do" label="Must do" row={mustDo}>
            <FormControlLabel
              control={
                <Switch
                  name="mustDo"
                  disabled={!enabled}
                  checked={mustDo.value}
                  onChange={(_, checked) => mustDo.commit(checked)}
                />
              }
              label="Must Do In Vacation"
            />
          </InlineRowField>

          <InlineRowField id="suspended" label="Suspended" row={suspended}>
            <FormControlLabel
              control={
                <Switch
                  name="suspended"
                  disabled={!enabled}
                  checked={suspended.value}
                  onChange={(_, checked) => suspended.commit(checked)}
                />
              }
              label="Suspended"
            />
          </InlineRowField>

          <InlineRowField id="dates" label="Active between" row={dates}>
            <Stack
              spacing={1.25}
              useFlexGap
              direction={isBigScreen ? "row" : "column"}
            >
              <FormControl fullWidth>
                <InputLabel htmlFor="chore-start-at-date" shrink>
                  Start at date
                </InputLabel>
                <OutlinedInput
                  id="chore-start-at-date"
                  type="date"
                  notched
                  label="Start at date"
                  name="startAtDate"
                  disabled={!enabled}
                  value={dates.value.start}
                  onChange={(e) =>
                    dates.commit(
                      { ...dates.value, start: e.target.value },
                      TYPING_SAVE_AFTER_MS,
                    )
                  }
                />
              </FormControl>
              <FormControl fullWidth>
                <InputLabel htmlFor="chore-end-at-date" shrink>
                  End at date [optional]
                </InputLabel>
                <OutlinedInput
                  id="chore-end-at-date"
                  type="date"
                  notched
                  label="End at date [optional]"
                  name="endAtDate"
                  disabled={!enabled}
                  value={dates.value.end}
                  onChange={(e) =>
                    dates.commit(
                      { ...dates.value, end: e.target.value },
                      TYPING_SAVE_AFTER_MS,
                    )
                  }
                />
              </FormControl>
            </Stack>
          </InlineRowField>
        </Stack>
      </StrataSection>
      <EntityLocationMapSection location={props.location} />
    </>
  );
}
