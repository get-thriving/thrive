import { z } from "zod";
import type {
  ADate,
  ChapterSummary,
  GoalSummary,
  Tag,
  TimePlanFindResultEntry,
} from "@jupiter/webapi-client";
import QuestionAnswerIcon from "@mui/icons-material/QuestionAnswer";
import TuneIcon from "@mui/icons-material/Tune";
import type {
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { useNavigation } from "react-router";
import { useContext } from "react";
import { DocsHelpSubject } from "@jupiter/webapi-client";

import {
  BY_YEAR_AND_MONTH,
  buildPeriodTree,
  pickLatest,
} from "#/core/common/period-tree";
import { PeriodTreeView } from "#/core/common/component/period-tree-view";
import { ChapterTag } from "#/core/apps/life_plan/sub/chapters/components/tag";
import { GoalTag } from "#/core/apps/life_plan/sub/goals/components/tag";
import { SlimChip } from "#/core/infra/component/chips";
import { useOpenLatestBranch } from "#/core/infra/component/layout/use-open-latest-branch";
import { UserLightChip } from "#/core/users/components/user-light-chip";
import { EntityNoNothingCard } from "#/core/infra/component/entity-no-nothing-card";
import { makeTrunkErrorBoundary } from "#/core/infra/component/error-boundary";
import { NestingAwareBlock } from "#/core/infra/component/layout/nesting-aware-block";
import { NestedOutlet } from "#/core/infra/component/layout/nested-outlet";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import {
  FilterManyOptions,
  NavSingle,
  SectionActions,
} from "#/core/infra/component/section-actions";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
import {
  ignoringTimePlanQueryChanges,
  TIME_PLANS_OWNED_PARAMS,
} from "#/core/apps/time_plans/should-revalidate";
import { useLoaderDataSafeForAnimation } from "#/core/infra/component/use-loader-data-for-animation";
import { standardShouldRevalidate } from "#/core/infra/should-revalidate";
import { getLoggedInApiClient } from "#/core/infra/api-clients.server";
import { openLatestBranch } from "#/core/infra/open-latest-branch.server";
import { useSectionFilters } from "#/core/infra/component/use-section-filter";
import type { StrataHandle } from "#/core/infra/strata/strata-handle";
import { strataTrunkLabel } from "#/core/infra/strata/strata-trunk-label";

export const handle = {
  displayType: DisplayType.TRUNK,
  strata: { size: "S", grow: true } satisfies StrataHandle,
  label: strataTrunkLabel,
};

export async function loader({ request }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const [summaryResponse, response, timePlanSettingsResponse, allTags] =
    await Promise.all([
      apiClient.application.getSummaries({
        include_chapters: true,
        include_goals: true,
      }),
      apiClient.timePlans.timePlanFind({
        allow_archived: false,
        include_notes: false,
        include_planning_tasks: false,
        include_life_plan_ref_ids: true,
        include_tags: true,
      }),
      apiClient.timePlans.timePlanLoadSettings({}),
      apiClient.tags.tagFind({
        allow_archived: false,
      }),
    ]);

  await openLatestBranch(request, apiClient, TRUNK_PATH, (today, userRefId) =>
    latestTimePlanPath(response.entries, today, userRefId),
  );

  return {
    entries: response.entries,
    timePlanSettings: timePlanSettingsResponse,
    allChapters: summaryResponse.chapters as Array<ChapterSummary>,
    allGoals: summaryResponse.goals as Array<GoalSummary>,
    allTags: allTags.tags as Array<Tag>,
  };
}

// The list of plans is the same list whichever plan is open and whichever
// panel is open on it, so none of that is a reason to load it again.
export const shouldRevalidate: ShouldRevalidateFunction =
  ignoringTimePlanQueryChanges(
    standardShouldRevalidate,
    TIME_PLANS_OWNED_PARAMS,
  );

const PANEL_ID = "time-plans";
const TRUNK_PATH = "/app/workspace/apps/time-plans";

/** Where the latest time plan is, the user's own first. */
function latestTimePlanPath(
  entries: Array<TimePlanFindResultEntry>,
  today: ADate,
  userRefId: string,
): string | undefined {
  const latest = pickLatest(
    entries.map((entry) => ({
      entity: entry,
      period: entry.time_plan.period,
      rightNow: entry.time_plan.right_now,
    })),
    today,
    (entry) => entry.owner.ref_id === userRefId,
  );
  return latest === undefined
    ? undefined
    : `${TRUNK_PATH}/${latest.time_plan.ref_id}`;
}

const FILTERS = z.object({
  tags: z.array(z.string()).default([]),
});

export default function TimePlans() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();

  const topLevelInfo = useContext(TopLevelInfoContext);
  const today = topLevelInfo.today;

  const navigation = useNavigation();
  const inputsEnabled = navigation.state === "idle";

  const [{ tags: selectedTagsRefId }, setFilters] = useSectionFilters(
    PANEL_ID,
    FILTERS,
  );

  const entries = loaderData.entries.filter((entry) => {
    if (selectedTagsRefId.length === 0) {
      return true;
    }
    return (
      entry.tags?.some((tag: Tag) => selectedTagsRefId.includes(tag.ref_id)) ??
      false
    );
  });
  const filtered = selectedTagsRefId.length > 0;
  const items = entries.map((entry) => ({
    entity: entry,
    period: entry.time_plan.period,
    rightNow: entry.time_plan.right_now,
  }));

  // The periods asked for in the settings that have no plan for now yet, to
  // make one for. Not while the list is filtered, where they'd be noise.
  const missingNow = filtered
    ? []
    : loaderData.timePlanSettings.periods
        .filter(
          (period) =>
            !loaderData.entries.some(
              (entry) =>
                entry.time_plan.period === period &&
                entry.time_plan.start_date <= today &&
                today <= entry.time_plan.end_date,
            ),
        )
        .map((period) => ({ period, date: today }));
  const tree = buildPeriodTree(items, missingNow, BY_YEAR_AND_MONTH);

  useOpenLatestBranch(
    latestTimePlanPath(loaderData.entries, today, topLevelInfo.user.ref_id),
  );

  const allGoalsByRefId = new Map(
    loaderData.allGoals?.map((g) => [g.ref_id, g]) ?? [],
  );
  const allChaptersByRefId = new Map(
    loaderData.allChapters?.map((c) => [c.ref_id, c]) ?? [],
  );

  return (
    <EntityPanel
      kind="trunk"
      key={"time-plans"}
      count={entries.length}
      returnLocation="/app/workspace"
      actions={
        <SectionActions
          id="time-plans"
          topLevelInfo={topLevelInfo}
          inputsEnabled={inputsEnabled}
          actions={[
            NavSingle({
              id: "trunk-new-leaf-entity",
              text: "New",
              link: "/app/workspace/apps/time-plans/new",
            }),
            NavSingle({
              id: "time-plans-questions",
              text: "Questions",
              link: `/app/workspace/apps/time-plans/questions`,
              icon: <QuestionAnswerIcon />,
            }),
            NavSingle({
              text: "Settings",
              link: `/app/workspace/apps/time-plans/settings`,
              icon: <TuneIcon />,
            }),
            FilterManyOptions(
              "Tags",
              loaderData.allTags.map((tag) => ({
                value: tag.ref_id,
                text: tag.name,
              })),
              selectedTagsRefId,
              (tags) => setFilters({ tags }),
            ),
          ]}
        />
      }
    >
      <NestingAwareBlock>
        {entries.length === 0 && (
          <EntityNoNothingCard
            title="You Have To Start Somewhere"
            message="There are no time plans to show. You can create a new time plan."
            newEntityLocations="/app/workspace/apps/time-plans/new"
            helpSubject={DocsHelpSubject.TIME_PLANS}
          />
        )}

        <PeriodTreeView
          id="time-plans-all"
          nodes={tree}
          today={today}
          entityId={(entry) => `time-plan-${entry.time_plan.ref_id}`}
          entityLink={(entry) =>
            `/app/workspace/apps/time-plans/${entry.time_plan.ref_id}`
          }
          entityExtra={(entry) => (
            <>
              <TimePlanLifePlanTags
                goals={(entry.goal_ref_ids ?? []).flatMap((refId) => {
                  const goal = allGoalsByRefId.get(refId);
                  return goal === undefined ? [] : [goal];
                })}
                chapters={(entry.chapter_ref_ids ?? []).flatMap((refId) => {
                  const chapter = allChaptersByRefId.get(refId);
                  return chapter === undefined ? [] : [chapter];
                })}
              />
              <UserLightChip
                user={entry.owner}
                currentUserRefId={topLevelInfo.user.ref_id}
              />
            </>
          )}
          createLink={(node) =>
            !filtered &&
            loaderData.timePlanSettings.periods.includes(node.period) &&
            node.start <= today &&
            today <= node.end
              ? `/app/workspace/apps/time-plans/new?initialPeriod=${node.period}&initialRightNow=${today}`
              : undefined
          }
        />
      </NestingAwareBlock>

      <NestedOutlet />
    </EntityPanel>
  );
}

// A plan says what it is for in a few small tags: up to three of its goals, or,
// with none, up to two of its chapters. Whatever else stays with the plan.
const MAX_GOAL_TAGS = 3;
const MAX_CHAPTER_TAGS = 2;

function TimePlanLifePlanTags(props: {
  goals: Array<GoalSummary>;
  chapters: Array<ChapterSummary>;
}) {
  if (props.goals.length > 0) {
    return (
      <>
        {props.goals.slice(0, MAX_GOAL_TAGS).map((goal) => (
          <GoalTag key={goal.ref_id} goal={goal} />
        ))}
        <MoreTag count={props.goals.length - MAX_GOAL_TAGS} />
      </>
    );
  }
  return (
    <>
      {props.chapters.slice(0, MAX_CHAPTER_TAGS).map((chapter) => (
        <ChapterTag key={chapter.ref_id} chapter={chapter} />
      ))}
      <MoreTag count={props.chapters.length - MAX_CHAPTER_TAGS} />
    </>
  );
}

function MoreTag(props: { count: number }) {
  if (props.count <= 0) {
    return null;
  }
  return <SlimChip label={`+${props.count}`} variant="outlined" />;
}

export const ErrorBoundary = makeTrunkErrorBoundary("/app/workspace", {
  error: () => `There was an error loading the time plans! Please try again!`,
});
