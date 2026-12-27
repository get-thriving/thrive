import type {
  ADate,
  AspectSummary,
  BigPlan,
  BigPlanLoadResult,
  BigPlanSummary,
  ChapterSummary,
  Contact,
  GoalSummary,
  LifePlan,
  Location,
  MilestoneSummary,
  Tag,
  UserLight,
} from "@jupiter/webapi-client";
import { NamedEntityTag, WorkspaceFeature } from "@jupiter/webapi-client";
import {
  Button,
  ButtonGroup,
  FormControl,
  OutlinedInput,
  Stack,
} from "@mui/material";
import type { ReactElement } from "react";
import { useMemo, useRef } from "react";

import { aDateToDate } from "#/core/common/adate";
import { DifficultySelect } from "#/core/common/component/difficulty-select";
import { EisenhowerSelect } from "#/core/common/component/eisenhower-select";
import { IsKeySelect } from "#/core/common/component/is-key-select";
import { SchedulingParamsBlock } from "#/core/common/component/scheduling-params-block";
import { entityLinkStd } from "#/core/common/entity-link";
import { ContactsEditor } from "#/core/common/sub/contacts/component/contacts-editor";
import { EntityLocationMapSection } from "#/core/common/sub/locations/component/entity-location-map-section";
import { LocationsEditor } from "#/core/common/sub/locations/component/locations-editor";
import { TagsEditor } from "#/core/common/sub/tags/component/tags-editor";
import {
  getSuggestedDatesForBigPlanActionableDate,
  getSuggestedDatesForBigPlanDueDate,
} from "#/core/common/suggested-date";
import { LifePlanAssociations } from "#/core/apps/life_plan/components/life-plan-associations";
import {
  linkedOnly,
  mergeForeignAspectSummaries,
  mergeForeignChapterSummaries,
  mergeForeignGoalSummaries,
} from "#/core/apps/life_plan/foreign-summaries";
import { lifePlanBirthdayDate } from "#/core/apps/life_plan/root";
import { findActiveChaptersForSuggestions } from "#/core/apps/life_plan/sub/chapters/root";
import { BigPlanDonePctBigTag } from "#/core/apps/big_plans/component/done-pct-big-tag";
import { BigPlanMultiSelect } from "#/core/apps/big_plans/component/multi-select";
import type { BigPlanLifePlanValue } from "#/core/apps/big_plans/inline-rows";
import {
  bigPlanDatesProblem,
  bigPlanNameProblem,
  bigPlanRowFields,
  bigPlanRowValues,
  bigPlanStatusMoves,
} from "#/core/apps/big_plans/inline-rows";
import { bigPlanDonePct } from "#/core/apps/big_plans/root";
import { bigPlanStatusName } from "#/core/apps/big_plans/status";
import { DateInputWithSuggestions } from "#/core/infra/component/date-input-with-suggestions";
import { InlineRowField } from "#/core/infra/component/inline-row";
import { StrataSection } from "#/core/infra/component/strata-section";
import { useBigScreen } from "#/core/infra/component/use-big-screen";
import { useInlineRow } from "#/core/infra/component/use-inline-row";
import type { TopLevelInfo } from "#/core/infra/top-level-context";
import { isWorkspaceFeatureAvailable } from "#/core/workspaces/root";

// How long typing in a box must stop for before what is typed is saved.
const TYPING_SAVE_AFTER_MS = 600;

interface BigPlanInlineEditorProps {
  /** The big plan's own page, whose action takes the rows. */
  action: string;
  /** The section's title, where the page shows more than this. */
  title?: string;
  topLevelInfo: TopLevelInfo;
  lifePlan: LifePlan | null;
  allAspects: AspectSummary[];
  allChapters: ChapterSummary[];
  allGoals: GoalSummary[];
  allMilestones: MilestoneSummary[];
  allBigPlans: BigPlanSummary[];
  allTags: Array<Tag>;
  tags: Array<Tag>;
  allContacts: Array<Contact>;
  contacts: Array<Contact>;
  location?: Location | null;
  inputsEnabled: boolean;
  entityOwner?: UserLight;
  bigPlan: BigPlan;
  bigPlanInfo: Pick<
    BigPlanLoadResult,
    "aspect" | "chapter" | "goal" | "milestones" | "stats"
  >;
  /** The section's actions, such as refreshing its stats. */
  actions?: ReactElement;
}

/**
 * A big plan's properties, edited in place (ADR 0029). Each row saves on its
 * own when it changes, and says whether it is saved; there is no Save.
 */
export function BigPlanInlineEditor(props: BigPlanInlineEditorProps) {
  const isBigScreen = useBigScreen();
  const saved = bigPlanRowValues(props.bigPlan);
  const enabled = props.inputsEnabled;
  const fields = bigPlanRowFields;

  const name = useInlineRow({
    action: props.action,
    row: "name",
    saved: saved.name,
    toFields: fields.name,
    validate: bigPlanNameProblem,
  });
  const key = useInlineRow({
    action: props.action,
    row: "key",
    saved: saved.key,
    toFields: fields.key,
  });
  const status = useInlineRow({
    action: props.action,
    row: "status",
    saved: saved.status,
    toFields: fields.status,
  });
  const lifePlan = useInlineRow({
    action: props.action,
    row: "life-plan",
    saved: saved.lifePlan,
    toFields: fields.lifePlan,
  });
  const dependencies = useInlineRow({
    action: props.action,
    row: "dependencies",
    saved: saved.dependencies,
    toFields: fields.dependencies,
  });
  const eisen = useInlineRow({
    action: props.action,
    row: "eisen",
    saved: saved.eisen,
    toFields: fields.eisen,
  });
  const difficulty = useInlineRow({
    action: props.action,
    row: "difficulty",
    saved: saved.difficulty,
    toFields: fields.difficulty,
  });
  const dates = useInlineRow({
    action: props.action,
    row: "dates",
    saved: saved.dates,
    toFields: fields.dates,
    validate: bigPlanDatesProblem,
  });
  const calendar = useInlineRow({
    action: props.action,
    row: "calendar",
    saved: saved.calendar,
    toFields: fields.calendar,
  });

  // The life plan picker reports an aspect change as three changes at once
  // (the aspect, then the chapter and goal it clears): they are put together
  // here, so the row saves them as one.
  const lifePlanValue = useRef<BigPlanLifePlanValue>(lifePlan.value);
  lifePlanValue.current = lifePlan.value;
  const changeLifePlan = (patch: Partial<BigPlanLifePlanValue>) => {
    lifePlanValue.current = { ...lifePlanValue.current, ...patch };
    lifePlan.commit(lifePlanValue.current);
  };

  // Shared big plans may reference life-plan entities from another
  // workspace. Include those for display, but keep associations read-only.
  const lifePlanAssociationsInWorkspace = props.allAspects.some(
    (aspect) => aspect.ref_id === props.bigPlan.aspect_ref_id,
  );
  const allAspects = useMemo(
    () =>
      mergeForeignAspectSummaries(
        props.allAspects,
        linkedOnly(props.bigPlanInfo.aspect, props.bigPlan.aspect_ref_id),
      ),
    [props.allAspects, props.bigPlanInfo.aspect, props.bigPlan.aspect_ref_id],
  );
  const allChapters = useMemo(
    () =>
      mergeForeignChapterSummaries(
        props.allChapters,
        linkedOnly(props.bigPlanInfo.chapter, props.bigPlan.chapter_ref_id),
      ),
    [
      props.allChapters,
      props.bigPlanInfo.chapter,
      props.bigPlan.chapter_ref_id,
    ],
  );
  const allGoals = useMemo(
    () =>
      mergeForeignGoalSummaries(
        props.allGoals,
        linkedOnly(props.bigPlanInfo.goal, props.bigPlan.goal_ref_id),
      ),
    [props.allGoals, props.bigPlanInfo.goal, props.bigPlan.goal_ref_id],
  );
  const birthday = props.lifePlan ? lifePlanBirthdayDate(props.lifePlan) : null;
  const today = aDateToDate(props.topLevelInfo.today);
  const chaptersForSuggestions = birthday
    ? findActiveChaptersForSuggestions(
        allChapters.filter(
          (chapter) => chapter.aspect_ref_id === lifePlan.value.aspect,
        ),
        birthday,
        today,
        props.allMilestones,
      )
    : [];

  const milestonesLeft = props.bigPlanInfo.milestones.filter(
    (m) => aDateToDate(m.date) > today,
  ).length;
  const owner = entityLinkStd(NamedEntityTag.BIG_PLAN, props.bigPlan.ref_id);

  return (
    <>
      <StrataSection
        id="big-plan-properties-section"
        fixed
        title={props.title ?? "Properties"}
        actions={props.actions}
      >
        <Stack spacing={1.5} useFlexGap>
          <InlineRowField id="name" label="Name" row={name}>
            <Stack direction="row" spacing={1} useFlexGap>
              <OutlinedInput
                id="big-plan-name-input"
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

          <InlineRowField
            id="status"
            label={`Status · ${bigPlanStatusName(status.value)}`}
            row={status}
          >
            <Stack spacing={1} useFlexGap>
              <BigPlanDonePctBigTag
                donePct={bigPlanDonePct(props.bigPlan, props.bigPlanInfo.stats)}
                shouldShowMilestonesLeft={
                  props.bigPlanInfo.milestones.length > 0
                }
                milestonesLeft={milestonesLeft}
              />
              <ButtonGroup fullWidth size="small" disabled={!enabled}>
                {bigPlanStatusMoves(status.value).map((move, index, moves) => (
                  <Button
                    key={move.text}
                    variant={
                      moves.length > 1 && index === 0 ? "contained" : "outlined"
                    }
                    onClick={() => status.commit(move.to)}
                  >
                    {move.text}
                  </Button>
                ))}
              </ButtonGroup>
            </Stack>
          </InlineRowField>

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
                birthday={birthday!}
                today={today}
                allMilestones={props.allMilestones}
              />
            </InlineRowField>
          )}

          <InlineRowField
            id="dependencies"
            label="Depends On"
            row={dependencies}
          >
            <BigPlanMultiSelect
              name="dependencyRefIds"
              label="Depends On"
              inputsEnabled={enabled}
              disabled={!enabled}
              allBigPlans={props.allBigPlans}
              exceptRefId={props.bigPlan.ref_id}
              value={dependencies.value}
              onChange={(value) =>
                dependencies.commit(value as string[], TYPING_SAVE_AFTER_MS)
              }
            />
          </InlineRowField>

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

          <InlineRowField id="dates" label="Dates" row={dates}>
            <Stack direction={isBigScreen ? "row" : "column"} spacing={1}>
              <FormControl fullWidth>
                <DateInputWithSuggestions
                  name="actionableDate"
                  label="Actionable from"
                  inputsEnabled={enabled}
                  value={dates.value.actionableDate}
                  onChange={(date) =>
                    dates.commit({
                      ...dates.value,
                      actionableDate: (date as ADate | undefined) || null,
                    })
                  }
                  suggestedDates={getSuggestedDatesForBigPlanActionableDate(
                    props.topLevelInfo.today,
                    undefined,
                    chaptersForSuggestions,
                  )}
                />
              </FormControl>
              <FormControl fullWidth>
                <DateInputWithSuggestions
                  name="dueDate"
                  label="Due"
                  inputsEnabled={enabled}
                  value={dates.value.dueDate}
                  onChange={(date) =>
                    dates.commit({
                      ...dates.value,
                      dueDate: (date as ADate | undefined) || null,
                    })
                  }
                  suggestedDates={getSuggestedDatesForBigPlanDueDate(
                    props.topLevelInfo.today,
                    undefined,
                    chaptersForSuggestions,
                  )}
                />
              </FormControl>
            </Stack>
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
        </Stack>
      </StrataSection>
      <EntityLocationMapSection location={props.location} />
    </>
  );
}
