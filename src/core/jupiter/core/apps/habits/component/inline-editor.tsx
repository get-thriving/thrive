import type {
  Aspect,
  AspectSummary,
  Chapter,
  ChapterSummary,
  Contact,
  Goal,
  GoalSummary,
  Habit,
  HabitStack,
  LifePlan,
  Location,
  MilestoneSummary,
  Tag,
  UserLight,
} from "@jupiter/webapi-client";
import {
  HabitRepeatsStrategy,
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
import { HabitRepeatStrategySelect } from "#/core/apps/habits/component/repeat-strategy-select";
import { HabitStackSelectSingle } from "#/core/apps/habits/component/stack-select-single";
import type { HabitLifePlanValue } from "#/core/apps/habits/inline-rows";
import {
  habitNameProblem,
  habitRepeatsProblem,
  habitRowFields,
  habitRowValues,
} from "#/core/apps/habits/inline-rows";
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

interface HabitInlineEditorProps {
  /** The habit's own page, whose action takes the rows. */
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
  habit: Habit;
  allStacks: HabitStack[];
}

/**
 * A habit's properties, edited in place (ADR 0029). Each row saves on its own
 * when it changes, and says whether it is saved; there is no Save. A change
 * only changes the habit: its tasks follow it when it is synced.
 */
export function HabitInlineEditor(props: HabitInlineEditorProps) {
  const isBigScreen = useBigScreen();
  const saved = habitRowValues(props.habit);
  const period = props.habit.gen_params.period;
  const enabled = props.inputsEnabled;

  const name = useInlineRow({
    action: props.action,
    row: "name",
    saved: saved.name,
    toFields: habitRowFields.name,
    validate: habitNameProblem,
  });
  const key = useInlineRow({
    action: props.action,
    row: "key",
    saved: saved.key,
    toFields: habitRowFields.key,
  });
  const suspended = useInlineRow({
    action: props.action,
    row: "suspended",
    saved: saved.suspended,
    toFields: habitRowFields.suspended,
  });
  const lifePlan = useInlineRow({
    action: props.action,
    row: "life-plan",
    saved: saved.lifePlan,
    toFields: habitRowFields.lifePlan,
  });
  const stack = useInlineRow({
    action: props.action,
    row: "stack",
    saved: saved.stack,
    toFields: habitRowFields.stack,
  });
  const eisen = useInlineRow({
    action: props.action,
    row: "eisen",
    saved: saved.eisen,
    toFields: habitRowFields.eisen,
  });
  const difficulty = useInlineRow({
    action: props.action,
    row: "difficulty",
    saved: saved.difficulty,
    toFields: habitRowFields.difficulty,
  });
  const taskWindow = useInlineRow({
    action: props.action,
    row: "window",
    saved: saved.window,
    toFields: habitRowFields.window,
  });
  const skipRule = useInlineRow({
    action: props.action,
    row: "skip-rule",
    saved: saved.skipRule,
    toFields: habitRowFields.skipRule,
    validate: skipRuleProblem,
  });
  const repeats = useInlineRow({
    action: props.action,
    row: "repeats",
    saved: saved.repeats,
    toFields: habitRowFields.repeats,
    validate: habitRepeatsProblem(period),
  });
  const calendar = useInlineRow({
    action: props.action,
    row: "calendar",
    saved: saved.calendar,
    toFields: habitRowFields.calendar,
  });

  // The life plan picker reports an aspect change as three changes at once
  // (the aspect, then the chapter and goal it clears): they are put together
  // here, so the row saves them as one.
  const lifePlanValue = useRef<HabitLifePlanValue>(lifePlan.value);
  lifePlanValue.current = lifePlan.value;
  const changeLifePlan = (patch: Partial<HabitLifePlanValue>) => {
    lifePlanValue.current = { ...lifePlanValue.current, ...patch };
    lifePlan.commit(lifePlanValue.current);
  };

  // Shared habits may reference life-plan entities from another workspace.
  // Include those for display, but keep associations read-only.
  const lifePlanAssociationsInWorkspace = props.allAspects.some(
    (aspect) => aspect.ref_id === props.habit.aspect_ref_id,
  );
  const allAspects = useMemo(
    () =>
      mergeForeignAspectSummaries(
        props.allAspects,
        linkedOnly(props.aspect, props.habit.aspect_ref_id),
      ),
    [props.allAspects, props.aspect, props.habit.aspect_ref_id],
  );
  const allChapters = useMemo(
    () =>
      mergeForeignChapterSummaries(
        props.allChapters,
        linkedOnly(props.chapter, props.habit.chapter_ref_id),
      ),
    [props.allChapters, props.chapter, props.habit.chapter_ref_id],
  );
  const allGoals = useMemo(
    () =>
      mergeForeignGoalSummaries(
        props.allGoals,
        linkedOnly(props.goal, props.habit.goal_ref_id),
      ),
    [props.allGoals, props.goal, props.habit.goal_ref_id],
  );
  const birthdayDate = props.lifePlan
    ? lifePlanBirthdayDate(props.lifePlan)
    : null;

  const owner = entityLinkStd(NamedEntityTag.HABIT, props.habit.ref_id);
  const stacksOfPeriod = props.allStacks.filter(
    (habitStack) => habitStack.period === period,
  );

  return (
    <>
      <StrataSection
        id="habit-properties-section"
        fixed
        title={props.title ?? "Properties"}
        actions={props.actions}
        // Plain text, like the period: the buttons are in the Sync section.
        summary={
          props.habit.sync_pending_since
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
                id="habit-name-input"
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
                    <HabitStackSelectSingle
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
            <FormLabel id="habit-period">Period</FormLabel>
            {/* A habit keeps the period it was made with. */}
            <ToggleButtonGroup
              value={period}
              exclusive
              fullWidth
              size="small"
              aria-labelledby="habit-period"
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
                id="habit-window"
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

          {period !== RecurringTaskPeriod.DAILY && (
            <InlineRowField id="repeats" label="Repeats" row={repeats}>
              <Stack direction="row" spacing={1.25} useFlexGap>
                <FormControl sx={{ flexGrow: 3 }}>
                  <HabitRepeatStrategySelect
                    name="repeatsStrategy"
                    inputsEnabled={enabled}
                    allowNone
                    value={repeats.value.strategy ?? "none"}
                    onChange={(strategy) =>
                      repeats.commit(
                        strategy === "none"
                          ? { strategy: null, count: null }
                          : {
                              strategy: strategy as HabitRepeatsStrategy,
                              count: repeats.value.count ?? 2,
                            },
                      )
                    }
                  />
                </FormControl>
                {repeats.value.strategy !== null && (
                  <FormControl sx={{ flexGrow: 1, minWidth: "8rem" }}>
                    <InputLabel htmlFor="habit-repeats-count">
                      {timesInPeriod(period)}
                    </InputLabel>
                    <OutlinedInput
                      id="habit-repeats-count"
                      label={timesInPeriod(period)}
                      type="number"
                      inputProps={{ min: 2 }}
                      disabled={!enabled}
                      value={repeats.value.count ?? ""}
                      onChange={(e) =>
                        repeats.commit(
                          {
                            ...repeats.value,
                            count:
                              e.target.value === ""
                                ? null
                                : parseInt(e.target.value, 10),
                          },
                          TYPING_SAVE_AFTER_MS,
                        )
                      }
                    />
                  </FormControl>
                )}
              </Stack>
            </InlineRowField>
          )}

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
        </Stack>
      </StrataSection>
      <EntityLocationMapSection location={props.location} />
    </>
  );
}

function timesInPeriod(period: RecurringTaskPeriod): string {
  switch (period) {
    case RecurringTaskPeriod.DAILY:
      return "Times a day";
    case RecurringTaskPeriod.WEEKLY:
      return "Times a week";
    case RecurringTaskPeriod.MONTHLY:
      return "Times a month";
    case RecurringTaskPeriod.QUARTERLY:
      return "Times a quarter";
    case RecurringTaskPeriod.YEARLY:
      return "Times a year";
  }
}
