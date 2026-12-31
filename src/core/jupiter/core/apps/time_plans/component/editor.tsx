import type {
  ADate,
  Aspect,
  AspectSummary,
  Chapter,
  ChapterSummary,
  Goal,
  GoalSummary,
  LifePlan,
  MilestoneSummary,
  RecurringTaskPeriod,
  Tag,
  TimePlan,
} from "@jupiter/webapi-client";
import { NamedEntityTag, WorkspaceFeature } from "@jupiter/webapi-client";
import { FormControl, OutlinedInput, Stack } from "@mui/material";
import { useMemo } from "react";

import { aDateToDate } from "#/core/common/adate";
import { entityLinkStd } from "#/core/common/entity-link";
import { PeriodSelect } from "#/core/common/component/period-select";
import { TagsEditor } from "#/core/common/sub/tags/component/tags-editor";
import { isWorkspaceFeatureAvailable } from "#/core/workspaces/root";
import { InlineRowField } from "#/core/infra/component/inline-row";
import { StrataSection } from "#/core/infra/component/strata-section";
import { useBigScreen } from "#/core/infra/component/use-big-screen";
import { useInlineRow } from "#/core/infra/component/use-inline-row";
import type { TopLevelInfo } from "#/core/infra/top-level-context";
import { ChapterMultiSelect } from "#/core/apps/life_plan/sub/chapters/components/multi-select";
import { AspectMultiSelect } from "#/core/apps/life_plan/sub/aspects/component/multi-select";
import { lifePlanBirthdayDate } from "#/core/apps/life_plan/root";
import { GoalMultiSelect } from "#/core/apps/life_plan/sub/goals/components/multi-select";
import {
  mergeForeignAspectSummaries,
  mergeForeignChapterSummaries,
  mergeForeignGoalSummaries,
} from "#/core/apps/life_plan/foreign-summaries";

interface TimePlanEditorProps {
  /**
   * The page whose action takes the rows. A published time plan has none: it
   * is shown with its inputs off, so it never saves.
   */
  action?: string;
  timePlan: TimePlan;
  tags: Array<Tag>;
  allTags: Array<Tag>;
  aspects: Array<Aspect>;
  chapters: Array<Chapter>;
  goals: Array<Goal>;
  lifePlan?: LifePlan;
  allAspects?: Array<AspectSummary>;
  allChapters?: Array<ChapterSummary>;
  allGoals?: Array<GoalSummary>;
  allMilestones?: Array<MilestoneSummary>;
  inputsEnabled: boolean;
  corePropertyEditable: boolean;
  topLevelInfo: TopLevelInfo;
}

const refIdsToField = (refIds: Array<string>) => refIds.join(",");

/**
 * A time plan's properties, edited in place (ADR 0029): its date, its period
 * and each kind of life plan link are a row each, and save as they change. A
 * generated time plan keeps its date and period.
 */
export function TimePlanEditor(props: TimePlanEditorProps) {
  const isBigScreen = useBigScreen();
  const { timePlan, tags, allTags, aspects, chapters, goals } = props;
  const timeConfigEditable = props.inputsEnabled && props.corePropertyEditable;
  const action = props.action ?? "";

  const rightNow = useInlineRow({
    action,
    row: "right-now",
    saved: timePlan.right_now,
    toFields: (value: ADate) => ({ rightNow: value }),
    validate: (value: ADate) => (value ? null : "A time plan needs a date"),
  });
  const period = useInlineRow({
    action,
    row: "period",
    saved: timePlan.period,
    toFields: (value: RecurringTaskPeriod) => ({ period: value }),
  });
  const aspectLinks = useInlineRow({
    action,
    row: "aspects",
    saved: aspects.map((p) => p.ref_id),
    toFields: (value: Array<string>) => ({
      aspectRefIds: refIdsToField(value),
    }),
  });
  const chapterLinks = useInlineRow({
    action,
    row: "chapters",
    saved: chapters.map((c) => c.ref_id),
    toFields: (value: Array<string>) => ({
      chapterRefIds: refIdsToField(value),
    }),
  });
  const goalLinks = useInlineRow({
    action,
    row: "goals",
    saved: goals.map((g) => g.ref_id),
    toFields: (value: Array<string>) => ({
      goalRefIds: refIdsToField(value),
    }),
  });

  // Shared time plans may reference life-plan entities from another workspace.
  // Include those for display, but keep associations read-only.
  const lifePlanAssociationsInWorkspace = aspects.every((aspect) =>
    (props.allAspects ?? []).some((entry) => entry.ref_id === aspect.ref_id),
  );
  const allAspects = useMemo(
    () => mergeForeignAspectSummaries(props.allAspects ?? [], aspects),
    [props.allAspects, aspects],
  );
  const allChapters = useMemo(
    () => mergeForeignChapterSummaries(props.allChapters ?? [], chapters),
    [props.allChapters, chapters],
  );
  const allGoals = useMemo(
    () => mergeForeignGoalSummaries(props.allGoals ?? [], goals),
    [props.allGoals, goals],
  );
  const lifePlanInputsEnabled =
    props.inputsEnabled && lifePlanAssociationsInWorkspace;

  return (
    <StrataSection id="time-plan-properties-section" fixed title="Properties">
      <Stack
        direction={isBigScreen ? "row" : "column"}
        spacing={1.25}
        useFlexGap
      >
        <FormControl fullWidth={!isBigScreen}>
          <InlineRowField id="right-now" label="The Date" row={rightNow}>
            <OutlinedInput
              id="rightNow-input"
              type="date"
              name="rightNow"
              fullWidth
              inputProps={{ "aria-label": "The Date" }}
              disabled={!timeConfigEditable}
              value={rightNow.value}
              onChange={(e) => rightNow.commit(e.target.value as ADate)}
            />
          </InlineRowField>
        </FormControl>

        <FormControl fullWidth={!isBigScreen}>
          <InlineRowField id="period" label="Period" row={period}>
            <PeriodSelect
              labelId="period"
              label="Period"
              name="period"
              inputsEnabled={timeConfigEditable}
              value={period.value}
              onChange={(value) => period.commit(value as RecurringTaskPeriod)}
              compact
            />
          </InlineRowField>
        </FormControl>

        <FormControl fullWidth={!isBigScreen} sx={{ minWidth: 0 }}>
          <TagsEditor
            name="tags_names"
            allTags={allTags}
            defaultValue={tags.map((t) => t.ref_id)}
            inputsEnabled={props.inputsEnabled}
            owner={entityLinkStd(NamedEntityTag.TIME_PLAN, timePlan.ref_id)}
            aloneOnLine={!isBigScreen}
          />
        </FormControl>

        {props.lifePlan &&
          isWorkspaceFeatureAvailable(
            props.topLevelInfo.workspace,
            WorkspaceFeature.LIFE_PLAN,
          ) && (
            <>
              <FormControl
                fullWidth={!isBigScreen}
                sx={{ width: isBigScreen ? "15%" : "100%" }}
              >
                <InlineRowField id="aspects" label="Aspect" row={aspectLinks}>
                  <AspectMultiSelect
                    name="aspectRefIds"
                    label="Aspect"
                    inputsEnabled={lifePlanInputsEnabled}
                    disabled={!lifePlanAssociationsInWorkspace}
                    allAspects={allAspects}
                    maxSelections={props.lifePlan.time_plan_max_life_plan_links}
                    value={aspectLinks.value}
                    onChange={(value) => aspectLinks.commit(value)}
                  />
                </InlineRowField>
              </FormControl>

              <FormControl
                fullWidth={!isBigScreen}
                sx={{ width: isBigScreen ? "15%" : "100%" }}
              >
                <InlineRowField
                  id="chapters"
                  label="Chapter"
                  row={chapterLinks}
                >
                  <ChapterMultiSelect
                    name="chapterRefIds"
                    label="Chapter"
                    inputsEnabled={lifePlanInputsEnabled}
                    disabled={!lifePlanAssociationsInWorkspace}
                    allChapters={allChapters}
                    maxSelections={props.lifePlan.time_plan_max_life_plan_links}
                    value={chapterLinks.value}
                    onChange={(value) => chapterLinks.commit(value)}
                    birthday={lifePlanBirthdayDate(props.lifePlan)}
                    today={aDateToDate(props.topLevelInfo.today)}
                    allMilestones={props.allMilestones ?? []}
                    allAspects={allAspects}
                  />
                </InlineRowField>
              </FormControl>

              <FormControl
                fullWidth={!isBigScreen}
                sx={{ width: isBigScreen ? "15%" : "100%" }}
              >
                <InlineRowField id="goals" label="Goal" row={goalLinks}>
                  <GoalMultiSelect
                    name="goalRefIds"
                    label="Goal"
                    inputsEnabled={lifePlanInputsEnabled}
                    disabled={!lifePlanAssociationsInWorkspace}
                    allGoals={allGoals}
                    maxSelections={props.lifePlan.time_plan_max_life_plan_links}
                    value={goalLinks.value}
                    onChange={(value) => goalLinks.commit(value)}
                  />
                </InlineRowField>
              </FormControl>
            </>
          )}
      </Stack>
    </StrataSection>
  );
}
