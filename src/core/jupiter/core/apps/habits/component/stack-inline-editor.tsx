import type {
  Aspect,
  AspectSummary,
  Chapter,
  ChapterSummary,
  Habit,
  HabitStack,
  Contact,
  Goal,
  GoalSummary,
  LifePlan,
  Location,
  MilestoneSummary,
  Tag,
  UserLight,
} from "@jupiter/webapi-client";
import { NamedEntityTag, WorkspaceFeature } from "@jupiter/webapi-client";
import { FormControl, OutlinedInput, Stack } from "@mui/material";
import { useMemo, useRef } from "react";
import type { ReactElement } from "react";

import { HabitSelectMultiple } from "#/core/apps/habits/component/select-multiple";
import { LifePlanAssociations } from "#/core/apps/life_plan/components/life-plan-associations";
import {
  linkedOnly,
  mergeForeignAspectSummaries,
  mergeForeignChapterSummaries,
  mergeForeignGoalSummaries,
} from "#/core/apps/life_plan/foreign-summaries";
import { lifePlanBirthdayDate } from "#/core/apps/life_plan/root";
import { aDateToDate } from "#/core/common/adate";
import { PeriodSelect } from "#/core/common/component/period-select";
import { entityLinkStd } from "#/core/common/entity-link";
import { periodName } from "#/core/common/recurring-task-period";
import type { StackLifePlanValue } from "#/core/common/stack-inline-rows";
import {
  stackNameProblem,
  stackRowFields,
  stackRowValues,
} from "#/core/common/stack-inline-rows";
import { ContactsEditor } from "#/core/common/sub/contacts/component/contacts-editor";
import { EntityLocationMapSection } from "#/core/common/sub/locations/component/entity-location-map-section";
import { LocationsEditor } from "#/core/common/sub/locations/component/locations-editor";
import { TagsEditor } from "#/core/common/sub/tags/component/tags-editor";
import { InlineRowField } from "#/core/infra/component/inline-row";
import { StrataSection } from "#/core/infra/component/strata-section";
import { useBigScreen } from "#/core/infra/component/use-big-screen";
import { useInlineRow } from "#/core/infra/component/use-inline-row";
import type { TopLevelInfo } from "#/core/infra/top-level-context";
import { isWorkspaceFeatureAvailable } from "#/core/workspaces/root";

interface HabitStackInlineEditorProps {
  /** The stack's own page, whose action takes the rows. */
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
  allHabits: Habit[];
  habits: Habit[];
  allTags: Array<Tag>;
  tags: Array<Tag>;
  allContacts: Array<Contact>;
  contacts: Array<Contact>;
  location?: Location | null;
  inputsEnabled: boolean;
  entityOwner?: UserLight;
  habitStack: HabitStack;
}

/**
 * A habit stack's properties, edited in place (ADR 0029). Each row saves on
 * its own when it changes, and says whether it is saved; there is no Save.
 * A stack makes no tasks, so nothing waits for a sync.
 */
export function HabitStackInlineEditor(props: HabitStackInlineEditorProps) {
  const isBigScreen = useBigScreen();
  const saved = stackRowValues(
    props.habitStack,
    props.habits.map((habit) => habit.ref_id),
  );
  const enabled = props.inputsEnabled;

  const name = useInlineRow({
    action: props.action,
    row: "name",
    saved: saved.name,
    toFields: stackRowFields.name,
    validate: stackNameProblem,
  });
  const members = useInlineRow({
    action: props.action,
    row: "members",
    saved: saved.members,
    toFields: stackRowFields.members,
  });
  const lifePlan = useInlineRow({
    action: props.action,
    row: "life-plan",
    saved: saved.lifePlan,
    toFields: stackRowFields.lifePlan,
  });

  // The life plan picker reports an aspect change as three changes at once
  // (the aspect, then the chapter and goal it clears): they are put together
  // here, so the row saves them as one.
  const lifePlanValue = useRef<StackLifePlanValue>(lifePlan.value);
  lifePlanValue.current = lifePlan.value;
  const changeLifePlan = (patch: Partial<StackLifePlanValue>) => {
    lifePlanValue.current = { ...lifePlanValue.current, ...patch };
    lifePlan.commit(lifePlanValue.current);
  };

  // Shared stacks may reference life-plan entities from another workspace.
  // Include those for display, but keep associations read-only.
  const lifePlanAssociationsInWorkspace = props.allAspects.some(
    (aspect) => aspect.ref_id === props.habitStack.aspect_ref_id,
  );
  const allAspects = useMemo(
    () =>
      mergeForeignAspectSummaries(
        props.allAspects,
        linkedOnly(props.aspect, props.habitStack.aspect_ref_id),
      ),
    [props.allAspects, props.aspect, props.habitStack.aspect_ref_id],
  );
  const allChapters = useMemo(
    () =>
      mergeForeignChapterSummaries(
        props.allChapters,
        linkedOnly(props.chapter, props.habitStack.chapter_ref_id),
      ),
    [props.allChapters, props.chapter, props.habitStack.chapter_ref_id],
  );
  const allGoals = useMemo(
    () =>
      mergeForeignGoalSummaries(
        props.allGoals,
        linkedOnly(props.goal, props.habitStack.goal_ref_id),
      ),
    [props.allGoals, props.goal, props.habitStack.goal_ref_id],
  );
  const birthdayDate = props.lifePlan
    ? lifePlanBirthdayDate(props.lifePlan)
    : null;

  const owner = entityLinkStd(
    NamedEntityTag.HABIT_STACK,
    props.habitStack.ref_id,
  );

  return (
    <>
      <StrataSection
        id="habit-stack-properties-section"
        fixed
        title={props.title ?? "Properties"}
        actions={props.actions}
        summary={periodName(props.habitStack.period)}
      >
        <Stack spacing={1.5} useFlexGap>
          <InlineRowField id="name" label="Name" row={name}>
            <OutlinedInput
              id="habit-stack-name-input"
              name="name"
              inputProps={{ "aria-label": "Name" }}
              fullWidth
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
          </InlineRowField>

          <FormControl fullWidth>
            {/* A stack keeps the period it was made with. */}
            <PeriodSelect
              labelId="period"
              label="Period"
              name="period"
              inputsEnabled={false}
              value={props.habitStack.period}
            />
          </FormControl>

          <InlineRowField id="members" label="Habits" row={members}>
            <FormControl fullWidth>
              <HabitSelectMultiple
                name="members"
                label="Habits"
                allHabits={props.allHabits}
                value={members.value}
                filterPeriod={props.habitStack.period}
                inputsEnabled={enabled}
                onChange={(value) => members.commit(value)}
              />
            </FormControl>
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

          {birthdayDate !== null &&
            isWorkspaceFeatureAvailable(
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
                  birthday={birthdayDate}
                  today={aDateToDate(props.topLevelInfo.today)}
                  allMilestones={props.allMilestones}
                />
              </InlineRowField>
            )}
        </Stack>
      </StrataSection>
      <EntityLocationMapSection location={props.location} />
    </>
  );
}
