import {
  InitiativeStatus,
  NamedEntityTag,
  TimePlanActivityFeasability,
  TimePlanActivityKind,
} from "@jupiter/webapi-client";
import { FormControl, FormLabel, Typography } from "@mui/material";
import { useContext, useState } from "react";
import type {
  ActionFunctionArgs,
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import {
  redirect,
  useActionData,
  useNavigation,
  useSearchParams,
} from "react-router";
import { z } from "zod";
import { parseForm, parseParams } from "zodix";

import { ActivityOptionsBar } from "#/core/apps/time_plans/component/activity-options-bar";
import { FromInitiativesList } from "#/core/apps/time_plans/component/from-initiatives-list";
import type { PlannableLink } from "#/core/apps/time_plans/from-initiatives";
import {
  dueInPlan,
  parsePlannable,
  plannableFromInitiatives,
  plannableTagsIn,
} from "#/core/apps/time_plans/from-initiatives";
import { TimePlanActivityFeasabilitySelect } from "#/core/apps/time_plans/sub/activity/component/feasability-select";
import { TimePlanActivitKindSelect } from "#/core/apps/time_plans/sub/activity/component/kind-select";
import { withTimePlanView } from "#/core/apps/time_plans/view-mode";
import { getLoggedInApiClient } from "#/core/infra/api-clients.server";
import { makeLeafErrorBoundary } from "#/core/infra/component/error-boundary";
import { FieldError, GlobalError } from "#/core/infra/component/errors";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import {
  ActionSingle,
  SectionActions,
} from "#/core/infra/component/section-actions";
import { SectionCard } from "#/core/infra/component/section-card";
import { useLoaderDataSafeForAnimation } from "#/core/infra/component/use-loader-data-for-animation";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import {
  handleActionApiError,
  handleLoaderApiError,
} from "#/core/infra/errors.server";
import { standardShouldRevalidate } from "#/core/infra/should-revalidate";
import type { StrataHandle } from "#/core/infra/strata/strata-handle";
import { toggled } from "#/core/infra/toggled";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";

const ParamsSchema = z.object({
  id: z.string(),
});

const AddFormSchema = z.object({
  intent: z.literal("add"),
  /** Entity links, with commas between them: `Habit:std:3,BigPlan:std:4`. */
  targets: z
    .string()
    .transform((s) => (s === "" ? [] : s.split(",").map(parsePlannable)))
    .refine((links): links is PlannableLink[] => !links.includes(null)),
  kind: z.nativeEnum(TimePlanActivityKind),
  feasability: z.nativeEnum(TimePlanActivityFeasability),
});

export const handle = {
  displayType: DisplayType.LEAF,
  strata: { size: "B" } satisfies StrataHandle,
  label: "Add from initiatives",
};

export async function loader({ request, params }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);

  try {
    const [summaries, timePlanResult, initiativesResult] = await Promise.all([
      apiClient.application.getSummaries({ include_workspace: true }),
      apiClient.timePlans.timePlanLoad({
        ref_id: id,
        allow_archived: false,
        include_targets: false,
        include_completed_nontarget: false,
        include_other_time_plans: false,
      }),
      apiClient.initiatives.initiativeFind({
        allow_archived: false,
        include_measures: true,
        include_tags: false,
        include_life_plan: true,
        include_notes: false,
        filter_statuses: [
          InitiativeStatus.IN_PROGRESS,
          InitiativeStatus.NOT_STARTED,
        ],
      }),
    ]);
    const timePlan = timePlanResult.time_plan;
    const tags = plannableTagsIn(timePlan, summaries.workspace!);
    const [habits, chores] = await Promise.all([
      tags.includes(NamedEntityTag.HABIT)
        ? apiClient.habits.habitFindSuitableForTimePlan({
            time_plan_ref_id: id,
          })
        : { entries: [] },
      tags.includes(NamedEntityTag.CHORE)
        ? apiClient.chores.choreFindSuitableForTimePlan({
            time_plan_ref_id: id,
          })
        : { entries: [] },
    ]);

    return {
      timePlan,
      activities: timePlanResult.activities,
      initiatives: initiativesResult.entries,
      tags,
      due: dueInPlan(habits.entries, chores.entries),
    };
  } catch (error) {
    handleLoaderApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export async function action({ request, url, params }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);
  const form = await parseForm(request, AddFormSchema);
  const refIdsOf = (tag: NamedEntityTag) =>
    form.targets.filter((it) => it.tag === tag).map((it) => it.refId);
  const bigPlanRefIds = refIdsOf(NamedEntityTag.BIG_PLAN);
  const habitRefIds = refIdsOf(NamedEntityTag.HABIT);
  const choreRefIds = refIdsOf(NamedEntityTag.CHORE);
  const common = {
    ref_id: id,
    kind: form.kind,
    feasability: form.feasability,
  };

  try {
    if (bigPlanRefIds.length > 0) {
      await apiClient.timePlans.timePlanAssociateWithBigPlans({
        ...common,
        big_plan_ref_ids: bigPlanRefIds,
        override_existing_dates: false,
      });
    }
    if (habitRefIds.length > 0) {
      await apiClient.timePlans.timePlanAssociateWithHabits({
        ...common,
        habit_ref_ids: habitRefIds,
      });
    }
    if (choreRefIds.length > 0) {
      await apiClient.timePlans.timePlanAssociateWithChores({
        ...common,
        chore_ref_ids: choreRefIds,
      });
    }

    // The panel was opened from a time plan being looked at one way or another,
    // and hands that back on the way out.
    return redirect(
      withTimePlanView(
        `/app/workspace/apps/time-plans/${id}`,
        url.searchParams,
      ),
    );
  } catch (error) {
    return handleActionApiError(error);
  }
}

export default function TimePlanAddFromInitiatives() {
  const [query] = useSearchParams();
  const { timePlan, activities, initiatives, tags, due } =
    useLoaderDataSafeForAnimation<typeof loader>();
  const actionData = useActionData<typeof action>();
  const navigation = useNavigation();
  const inputsEnabled = navigation.state === "idle" && !timePlan.archived;
  const topLevelInfo = useContext(TopLevelInfoContext);
  const [picked, setPicked] = useState(new Set<string>());

  const groups = plannableFromInitiatives(initiatives, {
    timePlan,
    activities,
    tags,
    due,
  });
  // Something may be in two initiatives, and what was picked may have been added
  // before something else failed.
  const targets = [
    ...new Set(
      groups.flatMap((group) => group.offered.map((it) => it.measure.subject)),
    ),
  ].filter((link) => picked.has(link));

  return (
    <EntityPanel
      kind="leaf"
      key={`time-plan-${timePlan.ref_id}/add-from-initiatives`}
      fakeKey={`time-plan-${timePlan.ref_id}/add-from-initiatives`}
      returnLocation={withTimePlanView(
        `/app/workspace/apps/time-plans/${timePlan.ref_id}`,
        query,
      )}
      inputsEnabled={inputsEnabled}
    >
      <GlobalError actionResult={actionData} />

      <SectionCard
        id="time-plan-from-initiatives"
        title="From Initiatives"
        actions={
          <SectionActions
            id="add-from-initiatives"
            topLevelInfo={topLevelInfo}
            inputsEnabled={inputsEnabled}
            actions={[
              ActionSingle({
                text: targets.length === 0 ? "Add" : `Add ${targets.length}`,
                value: "add",
                highlight: true,
                disabled: targets.length === 0,
              }),
            ]}
          />
        }
      >
        <ActivityOptionsBar>
          <FormControl fullWidth>
            <FormLabel id="kind">Kind</FormLabel>
            <TimePlanActivitKindSelect
              name="kind"
              defaultValue={TimePlanActivityKind.FINISH}
              inputsEnabled={inputsEnabled}
            />
            <FieldError actionResult={actionData} fieldName="/kind" />
          </FormControl>

          <FormControl fullWidth>
            <FormLabel id="feasability">Feasability</FormLabel>
            <TimePlanActivityFeasabilitySelect
              name="feasability"
              defaultValue={TimePlanActivityFeasability.NICE_TO_HAVE}
              inputsEnabled={inputsEnabled}
            />
            <FieldError actionResult={actionData} fieldName="/feasability" />
          </FormControl>
        </ActivityOptionsBar>

        <input type="hidden" name="targets" value={targets.join(",")} />

        {groups.length === 0 && (
          <Typography sx={{ color: "text.secondary" }}>
            No initiative that goes on in this period has something to do for
            it.
          </Typography>
        )}
        <FromInitiativesList
          groups={groups}
          picked={picked}
          onPick={(link) => setPicked((prev) => toggled(prev, link))}
        />
      </SectionCard>
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  (params, searchParams) =>
    withTimePlanView(
      `/app/workspace/apps/time-plans/${params.id}`,
      searchParams,
    ),
  ParamsSchema,
  {
    notFound: (params) => `Could not find time plan #${params.id}!`,
    error: (params) =>
      `There was an error loading time plan #${params.id}! Please try again!`,
  },
);
