import {
  NamedEntityTag,
  RecurringTaskPeriod,
  WorkspaceFeature,
} from "@jupiter/webapi-client";
import type { GoalSummary, Tag } from "@jupiter/webapi-client";
import type {
  ActionFunctionArgs,
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { redirect, useActionData, useNavigation } from "react-router";
import { useContext } from "react";
import { z } from "zod";
import { parseForm, parseParams } from "zodix";

import { noErrorNoData } from "#/core/infra/action-result";
import { sortJournalsNaturally } from "#/core/apps/journals/root";
import { allowUserChanges } from "#/core/apps/journals/source";
import { isWorkspaceFeatureAvailable } from "#/core/workspaces/root";
import { sortTimePlansNaturally } from "#/core/apps/time_plans/root";
import { EntityNoteEditor } from "#/core/infra/component/entity-note-editor";
import { makeLeafErrorBoundary } from "#/core/infra/component/error-boundary";
import { GlobalError } from "#/core/infra/component/errors";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import { StrataSection } from "#/core/infra/component/strata-section";
import { JournalStack } from "#/core/apps/journals/component/stack";
import { JournalEditor } from "#/core/apps/journals/component/editor";
import { ShowReport } from "#/core/report/component/show-report";
import { TimePlanStack } from "#/core/apps/time_plans/component/stack";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
import { accessStatusAllowsWriterOrAbove } from "#/core/common/sub/access/access-level";
import {
  handleActionApiError,
  handleLoaderApiError,
} from "#/core/infra/errors.server";
import { useLoaderDataSafeForAnimation } from "#/core/infra/component/use-loader-data-for-animation";
import { standardShouldRevalidate } from "#/core/infra/should-revalidate";
import { getLoggedInApiClient } from "#/core/infra/api-clients.server";
import type { StrataHandle } from "#/core/infra/strata/strata-handle";
import { strataEntityLabel } from "#/core/infra/strata/strata-entity-label";

const ParamsSchema = z.object({
  id: z.string(),
});

// Each row of the inline editor (ADR 0029): the date and the period of the
// journal, each changed alone.
const RowFormSchema = z.discriminatedUnion("row", [
  z.object({ row: z.literal("right-now"), rightNow: z.string() }),
  z.object({
    row: z.literal("period"),
    period: z.nativeEnum(RecurringTaskPeriod),
  }),
]);

const UpdateFormSchema = z.discriminatedUnion("intent", [
  z.object({
    intent: z.literal("refresh-stats"),
  }),
  z.object({
    intent: z.literal("archive"),
  }),
  z.object({
    intent: z.literal("remove"),
  }),
  z.object({
    intent: z.literal("create-publish"),
    publishOwner: z.string(),
  }),
  z.object({
    intent: z.literal("activate-publish"),
    publishEntityRefId: z.string(),
  }),
  z.object({
    intent: z.literal("to-draft-publish"),
    publishEntityRefId: z.string(),
  }),
]);

export const handle = {
  displayType: DisplayType.LEAF,
  strata: { size: "B", grow: true } satisfies StrataHandle,
  label: strataEntityLabel("Journal"),
};

export async function loader({ request, params }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);

  try {
    const summaryPromise = apiClient.application.getSummaries({
      include_workspace: true,
      include_aspects: true,
      include_goals: true,
    });
    const resultPromise = apiClient.journals.journalLoad({
      ref_id: id,
      allow_archived: true,
    });
    // The time plan lookup needs the workspace's features and the journal's
    // period, so it chains off both while everything else runs concurrently.
    const timePlanResultPromise = Promise.all([
      summaryPromise,
      resultPromise,
    ]).then(async ([summaryResponse, result]) => {
      const workspace = summaryResponse.workspace!;
      if (
        !isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.TIME_PLANS)
      ) {
        return undefined;
      }
      return await apiClient.timePlans.timePlanLoadForTimeDateAndPeriod({
        right_now: result.journal.right_now,
        period: result.journal.period,
        allow_archived: false,
      });
    });

    const [summaryResponse, allTags, result, timePlanResult] =
      await Promise.all([
        summaryPromise,
        apiClient.tags.tagFind({
          allow_archived: false,
        }),
        resultPromise,
        timePlanResultPromise,
      ]);

    return {
      allAspects: summaryResponse.aspects || undefined,
      allGoals: (summaryResponse.goals as Array<GoalSummary>) || undefined,
      journal: result.journal,
      journalStats: result.journal_stats,
      note: result.note,
      writingTask: result.writing_task,
      subPeriodJournals: result.sub_period_journals,
      timePlan: timePlanResult?.time_plan,
      subTimePlans: timePlanResult?.sub_period_time_plans ?? [],
      tags: result.tags,
      allTags: allTags.tags as Array<Tag>,
      publishEntity: result.publish_entity ?? null,
      owner: result.owner,
      accessStatus: result.access_status ?? null,
    };
  } catch (error) {
    handleLoaderApiError(error);
  }
}

export async function action({ request, params }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);
  const intent = (await request.clone().formData()).get("intent");

  // A row stays on the page, which loads again, as its name, report and the
  // time plans shown follow the date and the period.
  if (intent === "row") {
    try {
      const row = await parseForm(request, RowFormSchema);
      await apiClient.journals.journalChangeTimeConfig({
        ref_id: id,
        right_now:
          row.row === "right-now"
            ? { should_change: true, value: row.rightNow }
            : { should_change: false },
        period:
          row.row === "period"
            ? { should_change: true, value: row.period }
            : { should_change: false },
      });
      return noErrorNoData();
    } catch (error) {
      return handleActionApiError(error);
    }
  }

  const form = await parseForm(request, UpdateFormSchema);

  try {
    switch (form.intent) {
      case "refresh-stats": {
        await apiClient.journals.journalRefreshStats({
          ref_id: id,
        });
        return redirect(`/app/workspace/apps/journals/${id}`);
      }

      case "archive": {
        await apiClient.journals.journalArchive({
          ref_id: id,
        });
        return redirect(`/app/workspace/apps/journals`);
      }

      case "remove": {
        await apiClient.journals.journalRemove({
          ref_id: id,
        });
        return redirect(`/app/workspace/apps/journals`);
      }

      case "create-publish": {
        await apiClient.publish.publishEntityCreate({
          owner: form.publishOwner,
        });

        return redirect(`/app/workspace/apps/journals/${id}`);
      }

      case "activate-publish": {
        await apiClient.publish.publishEntityActivate({
          ref_id: form.publishEntityRefId,
        });

        return redirect(`/app/workspace/apps/journals/${id}`);
      }

      case "to-draft-publish": {
        await apiClient.publish.publishEntityToDraft({
          ref_id: form.publishEntityRefId,
        });

        return redirect(`/app/workspace/apps/journals/${id}`);
      }
    }
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export default function Journal() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const actionData = useActionData<typeof action>();
  const navigation = useNavigation();

  const topLevelInfo = useContext(TopLevelInfoContext);

  const corePropertyEditable = allowUserChanges(loaderData.journal.source);
  const inputsEnabled =
    navigation.state === "idle" &&
    !loaderData.journal.archived &&
    accessStatusAllowsWriterOrAbove(loaderData.accessStatus);

  const sortedSubJournals = sortJournalsNaturally(loaderData.subPeriodJournals);
  const sortedTimePlans = sortTimePlansNaturally(loaderData.subTimePlans);

  return (
    <EntityPanel
      kind="leaf"
      sectionsPanelId="journal"
      key={`journal-${loaderData.journal.ref_id}`}
      entityType={NamedEntityTag.JOURNAL}
      entityRefId={loaderData.journal.ref_id}
      fakeKey={`journal-${loaderData.journal.ref_id}`}
      showArchiveAndRemoveButton={corePropertyEditable}
      inputsEnabled={inputsEnabled}
      entityArchived={loaderData.journal.archived}
      returnLocation="/app/workspace/apps/journals"
      publishable
      publishEntity={loaderData.publishEntity ?? undefined}
      accessable
      accessOwner={loaderData.owner}
      accessStatus={loaderData.accessStatus}
    >
      <GlobalError actionResult={actionData} />
      <JournalEditor
        action={`/app/workspace/apps/journals/${loaderData.journal.ref_id}`}
        journal={loaderData.journal}
        tags={loaderData.tags}
        allTags={loaderData.allTags}
        inputsEnabled={inputsEnabled}
        corePropertyEditable={corePropertyEditable}
        topLevelInfo={topLevelInfo}
        entityOwner={loaderData.owner}
      />

      <StrataSection
        items={loaderData.note ? 1 : 0}
        id="journal-note"
        title="Note"
      >
        <EntityNoteEditor
          initialNote={loaderData.note}
          inputsEnabled={inputsEnabled}
        />
      </StrataSection>

      <StrataSection
        id="journal-report"
        title="Report"
        items={1}
        split={{ size: 2, grow: true }}
      >
        <ShowReport
          topLevelInfo={topLevelInfo}
          allAspects={loaderData.allAspects || []}
          allGoals={loaderData.allGoals || []}
          report={loaderData.journalStats.report}
        />
      </StrataSection>

      <StrataSection
        items={sortedSubJournals.length}
        split={{ size: 1 }}
        id="sub-journals"
        title="Other Journals in this Period"
      >
        <JournalStack
          topLevelInfo={topLevelInfo}
          journals={sortedSubJournals}
        />
      </StrataSection>

      {isWorkspaceFeatureAvailable(
        topLevelInfo.workspace,
        WorkspaceFeature.TIME_PLANS,
      ) &&
        (loaderData.timePlan || sortedTimePlans.length > 0) && (
          <StrataSection
            items={(loaderData.timePlan ? 1 : 0) + sortedTimePlans.length}
            id="sub-time-plans"
            title="Time Plans in this Period"
          >
            {loaderData.timePlan && (
              <TimePlanStack
                topLevelInfo={topLevelInfo}
                timePlans={[loaderData.timePlan]}
              />
            )}
            {sortedTimePlans.length > 0 && (
              <TimePlanStack
                topLevelInfo={topLevelInfo}
                timePlans={sortedTimePlans}
              />
            )}
          </StrataSection>
        )}
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  "/app/workspace/apps/journals",
  ParamsSchema,
  {
    notFound: (params) => `Could not find journal #${params.id}!`,
    error: (params) =>
      `There was an error loading journal #${params.id}! Please try again!`,
  },
);
