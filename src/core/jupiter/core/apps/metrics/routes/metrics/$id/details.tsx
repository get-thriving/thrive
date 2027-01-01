import { NamedEntityTag, InboxTaskStatus } from "@jupiter/webapi-client";
import type {
  ActionFunctionArgs,
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import {
  redirect,
  useActionData,
  useNavigation,
  useParams,
} from "react-router";
import { useContext } from "react";
import { z } from "zod";
import { parseForm, parseParams, parseQuery } from "zodix";

import { InInitiativesSection } from "#/core/apps/initiatives/sub/measure/component/in-initiatives-section";
import { loadInitiativesForSubject } from "#/core/apps/initiatives/sub/measure/load-for-subject.server";
import { MetricInlineEditor } from "#/core/apps/metrics/component/inline-editor";
import type { MetricRow } from "#/core/apps/metrics/inline-rows";
import {
  MetricRowFormSchema,
  SYNCED_METRIC_ROWS,
  metricRowUpdateArgs,
} from "#/core/apps/metrics/inline-rows";
import {
  metricPutBackUpdateArgs,
  metricSyncChanges,
} from "#/core/apps/metrics/sync-changes";
import { SyncSection } from "#/core/common/component/sync-section";
import { noErrorNoData, noErrorSomeData } from "#/core/infra/action-result";
import { sortInboxTasksNaturally } from "#/core/common/sub/inbox_tasks/root";
import { useMarkInboxTask } from "#/core/common/sub/inbox_tasks/use-mark-inbox-task";
import { EntityNoteEditor } from "#/core/infra/component/entity-note-editor";
import { InboxTaskStack } from "#/core/common/sub/inbox_tasks/component/stack";
import { makeLeafErrorBoundary } from "#/core/infra/component/error-boundary";
import { GlobalError } from "#/core/infra/component/errors";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
import { StrataSection } from "#/core/infra/component/strata-section";
import {
  SectionActions,
  ActionSingle,
} from "#/core/infra/component/section-actions";
import { noteStdOwner } from "#/core/common/sub/notes/note-std-owner";
import { accessStatusAllowsWriterOrAbove } from "#/core/common/sub/access/access-level";
import {
  handleActionApiError,
  handleLoaderApiError,
} from "#/core/infra/errors.server";
import { useLoaderDataSafeForAnimation } from "#/core/infra/component/use-loader-data-for-animation";
import { standardShouldRevalidate } from "#/core/infra/should-revalidate";
import { getLoggedInApiClient } from "#/core/infra/api-clients.server";

const ParamsSchema = z.object({
  id: z.string(),
});

const QuerySchema = z.object({
  collectionTasksRetrieveOffset: z
    .string()
    .transform((s) => parseInt(s, 10))
    .optional(),
});

const UpdateFormSchema = z.discriminatedUnion("intent", [
  z.object({
    intent: z.literal("gen"),
  }),
  z.object({
    intent: z.literal("put-back"),
  }),
  z.object({
    intent: z.literal("archive"),
  }),
  z.object({
    intent: z.literal("remove"),
  }),
  z.object({
    intent: z.literal("create-note"),
  }),
]);

export const handle = {
  displayType: DisplayType.LEAF,
  label: "Details",
};

export async function loader({ request, params }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);
  const query = parseQuery(request, QuerySchema);

  try {
    const [allTags, response, initiatives] = await Promise.all([
      apiClient.tags.tagFind({
        allow_archived: false,
      }),
      apiClient.metrics.metricLoad({
        ref_id: id,
        allow_archived: true,
        allow_archived_entries: false,
        collection_task_retrieve_offset: query.collectionTasksRetrieveOffset,
      }),
      apiClient.application
        .getSummaries({ include_workspace: true })
        .then(({ workspace }) =>
          loadInitiativesForSubject(apiClient, workspace!, {
            tag: NamedEntityTag.METRIC,
            refId: id,
          }),
        ),
    ]);

    return {
      metric: response.metric,
      note: response.note ?? null,
      tags: response.tags,
      collectionTasks: response.collection_tasks,
      collectionTasksTotalCnt: response.collection_tasks_total_cnt,
      collectionTasksPageSize: response.collection_tasks_page_size,
      allTags: allTags.tags,
      owner: response.owner,
      accessStatus: response.access_status ?? null,
      initiatives,
    };
  } catch (error) {
    handleLoaderApiError(error);
  }
}

export async function action({ request, params }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);
  const intent = (await request.clone().formData()).get("intent");

  // One row of the inline editor (ADR 0029): only its fields change, the
  // metric's tasks are left for a sync, and the page stays where it is.
  if (intent === "row") {
    try {
      const row = await parseForm(request, MetricRowFormSchema);
      const result = await apiClient.metrics.metricUpdate(
        metricRowUpdateArgs(id, row),
      );
      return noErrorSomeData({ updated_metric: result.updated_metric });
    } catch (error) {
      return handleActionApiError(error);
    }
  }

  const form = await parseForm(request, UpdateFormSchema);

  try {
    switch (form.intent) {
      case "gen": {
        await apiClient.metrics.metricRegen({
          ref_id: id,
        });

        // Stays on the page: the layout in its URL is left as it is.
        return noErrorNoData();
      }

      case "put-back": {
        // What the metric's tasks were made from: it is in sync once more.
        const { metric } = await apiClient.metrics.metricLoad({
          ref_id: id,
          allow_archived: false,
          allow_archived_entries: false,
        });
        await apiClient.metrics.metricUpdate(metricPutBackUpdateArgs(metric));

        // Stays on the page: the layout in its URL is left as it is.
        return noErrorNoData();
      }

      case "archive": {
        await apiClient.metrics.metricArchive({
          ref_id: id,
        });

        return redirect(`/app/workspace/apps/metrics/${id}`);
      }

      case "remove": {
        await apiClient.metrics.metricRemove({
          ref_id: id,
        });

        return redirect(`/app/workspace/apps/metrics`);
      }

      case "create-note": {
        await apiClient.notes.noteCreate({
          owner: noteStdOwner(NamedEntityTag.METRIC, id),
          content: [],
        });

        // Stays on the page: the layout in its URL is left as it is.
        return noErrorNoData();
      }
    }
  } catch (error) {
    return handleActionApiError(error);
  }
}

// A row of the inline editor already shows what it saved, so it is not
// loaded again after (ADR 0029); one its tasks copy is, so the Sync section
// follows.
export const shouldRevalidate: ShouldRevalidateFunction = (args) => {
  if (args.formData?.get("intent") === "row") {
    const row = args.formData.get("row") as MetricRow | null;
    if (row === null || !SYNCED_METRIC_ROWS.has(row)) {
      return false;
    }
  }
  return standardShouldRevalidate(args);
};

export default function MetricDetails() {
  const { id } = useParams();
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const actionData = useActionData<typeof action>();
  const navigation = useNavigation();
  const topLevelInfo = useContext(TopLevelInfoContext);

  const inputsEnabled =
    navigation.state === "idle" &&
    !loaderData.metric.archived &&
    accessStatusAllowsWriterOrAbove(loaderData.accessStatus);

  const sortedCollectionTasks = sortInboxTasksNaturally(
    loaderData.collectionTasks,
    { dueDateAscending: false },
  );

  const markCard = useMarkInboxTask();

  return (
    <EntityPanel
      kind="leaf"
      sectionsPanelId="metric"
      key={`metric-${id}/details`}
      entityType={NamedEntityTag.METRIC}
      entityRefId={loaderData.metric.ref_id}
      fakeKey={`metric-${id}/details`}
      showArchiveAndRemoveButton
      inputsEnabled={inputsEnabled}
      entityArchived={loaderData.metric.archived}
      returnLocation={`/app/workspace/apps/metrics/${id}`}
      accessable
      accessOwner={loaderData.owner}
      accessStatus={loaderData.accessStatus}
    >
      <GlobalError actionResult={actionData} />
      <MetricInlineEditor
        action={`/app/workspace/apps/metrics/${loaderData.metric.ref_id}/details`}
        topLevelInfo={topLevelInfo}
        allTags={loaderData.allTags}
        tags={loaderData.tags}
        inputsEnabled={inputsEnabled}
        entityOwner={loaderData.owner}
        metric={loaderData.metric}
      />

      <SyncSection
        kind="metric"
        noun="metric"
        topLevelInfo={topLevelInfo}
        inputsEnabled={inputsEnabled}
        pendingSince={loaderData.metric.sync_pending_since ?? null}
        changes={metricSyncChanges(loaderData.metric)}
      />

      <InInitiativesSection
        id="metric-initiatives"
        subject={{
          tag: NamedEntityTag.METRIC,
          refId: loaderData.metric.ref_id,
        }}
        entries={loaderData.initiatives}
        canAdd={!loaderData.metric.archived}
      />

      <StrataSection
        id="metric-note-section"
        items={loaderData.note ? 1 : 0}
        title="Note"
        actions={
          loaderData.note !== null ? undefined : (
            <SectionActions
              id="chore-note"
              topLevelInfo={topLevelInfo}
              inputsEnabled={inputsEnabled}
              actions={[
                ActionSingle({
                  text: "Create Note",
                  value: "create-note",
                  highlight: false,
                }),
              ]}
            />
          )
        }
      >
        {loaderData.note && (
          <>
            <EntityNoteEditor
              initialNote={loaderData.note}
              inputsEnabled={inputsEnabled}
            />
          </>
        )}
      </StrataSection>

      <StrataSection
        id="metric-collection-tasks"
        items={sortedCollectionTasks.length}
        split={{ size: 2 }}
        title="Collection Tasks"
      >
        <InboxTaskStack
          topLevelInfo={topLevelInfo}
          showOptions={{
            showStatus: true,
            showDueDate: true,
            showHandleMarkDone: true,
            showHandleMarkNotDone: true,
          }}
          inboxTasks={sortedCollectionTasks}
          withPages={{
            retrieveOffsetParamName: "collectionTasksRetrieveOffset",
            totalCnt: loaderData.collectionTasksTotalCnt,
            pageSize: loaderData.collectionTasksPageSize,
          }}
          onCardMarkDone={(it) => markCard(it, InboxTaskStatus.DONE)}
          onCardMarkNotDone={(it) => markCard(it, InboxTaskStatus.NOT_DONE)}
        />
      </StrataSection>
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  (params) => `/app/workspace/apps/metrics/${params.id}`,
  ParamsSchema,
  {
    notFound: (params) => `Could not find metric details for #${params.id}!`,
    error: (params) =>
      `There was an error loading metric details for #${params.id}! Please try again!`,
  },
);
