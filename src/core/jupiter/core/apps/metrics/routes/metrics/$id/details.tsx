import type { InboxTask } from "@jupiter/webapi-client";
import {
  NamedEntityTag,
  Difficulty,
  Eisen,
  InboxTaskStatus,
  MetricDirection,
  RecurringTaskPeriod,
} from "@jupiter/webapi-client";
import {
  FormControl,
  FormLabel,
  InputLabel,
  OutlinedInput,
  Stack,
} from "@mui/material";
import type {
  ActionFunctionArgs,
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import {
  redirect,
  useActionData,
  useFetcher,
  useNavigation,
  useParams,
} from "react-router";
import { useContext } from "react";
import { z } from "zod";
import { CheckboxAsString, parseForm, parseParams, parseQuery } from "zodix";

import { sortInboxTasksNaturally } from "#/core/common/sub/inbox_tasks/root";
import { EntityNoteEditor } from "#/core/infra/component/entity-note-editor";
import { IconSelector } from "#/core/infra/component/icon-selector";
import { MetricDirectionSelect } from "#/core/apps/metrics/component/direction-select";
import { InboxTaskStack } from "#/core/common/sub/inbox_tasks/component/stack";
import { makeLeafErrorBoundary } from "#/core/infra/component/error-boundary";
import { FieldError, GlobalError } from "#/core/infra/component/errors";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import { RecurringTaskGenParamsBlock } from "#/core/common/component/recurring-task-gen-params-block";
import { StandardDivider } from "#/core/infra/component/standard-divider";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
import { IsKeySelect } from "#/core/common/component/is-key-select";
import { StrataSection } from "#/core/infra/component/strata-section";
import {
  SectionActions,
  ActionSingle,
} from "#/core/infra/component/section-actions";
import { entityLinkStd } from "#/core/common/entity-link";
import { TagsEditor } from "#/core/common/sub/tags/component/tags-editor";
import { useBigScreen } from "#/core/infra/component/use-big-screen";
import { noteStdOwner } from "#/core/common/sub/notes/note-std-owner";
import { accessStatusAllowsWriterOrAbove } from "#/core/common/sub/access/access-level";
import {
  handleActionApiError,
  handleLoaderApiError,
} from "#/core/infra/errors.server";
import {
  SchedulingParamsFormFields,
  schedulingParamsUpdateArgs,
} from "#/core/common/scheduling-params-form";
import { SchedulingParamsBlock } from "#/core/common/component/scheduling-params-block";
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
    intent: z.literal("update"),
    name: z.string(),
    isKey: CheckboxAsString,
    icon: z.string().optional(),
    metricDirection: z.nativeEnum(MetricDirection),
    collectionPeriod: z
      .union([z.nativeEnum(RecurringTaskPeriod), z.literal("none")])
      .optional(),
    collectionEisen: z.nativeEnum(Eisen).optional(),
    collectionDifficulty: z.nativeEnum(Difficulty).optional(),
    collectionActionableFromDay: z.string().optional(),
    collectionActionableFromMonth: z.string().optional(),
    collectionDueAtDay: z.string().optional(),
    collectionDueAtMonth: z.string().optional(),
    ...SchedulingParamsFormFields,
  }),
  z.object({
    intent: z.literal("regen"),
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
    const allTags = await apiClient.tags.tagFind({
      allow_archived: false,
    });

    const response = await apiClient.metrics.metricLoad({
      ref_id: id,
      allow_archived: true,
      allow_archived_entries: false,
      collection_task_retrieve_offset: query.collectionTasksRetrieveOffset,
    });

    return {
      metric: response.metric,
      note: response.note,
      tags: response.tags,
      collectionTasks: response.collection_tasks,
      collectionTasksTotalCnt: response.collection_tasks_total_cnt,
      collectionTasksPageSize: response.collection_tasks_page_size,
      allTags: allTags.tags,
      owner: response.owner,
      accessStatus: response.access_status ?? null,
    };
  } catch (error) {
    handleLoaderApiError(error);
  }
}

export async function action({ request, params }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);
  const form = await parseForm(request, UpdateFormSchema);

  try {
    switch (form.intent) {
      case "update": {
        await apiClient.metrics.metricUpdate({
          ref_id: id,
          name: {
            should_change: true,
            value: form.name,
          },
          is_key: {
            should_change: true,
            value: form.isKey,
          },
          icon: {
            should_change: true,
            value: form.icon ?? null,
          },
          metric_direction: {
            should_change: true,
            value: form.metricDirection,
          },
          collection_period: {
            should_change: true,
            value:
              form.collectionPeriod === "none"
                ? null
                : (form.collectionPeriod ?? null),
          },
          collection_eisen: {
            should_change: true,
            value:
              form.collectionPeriod === "none"
                ? null
                : (form.collectionEisen ?? null),
          },
          collection_difficulty: {
            should_change: true,
            value:
              form.collectionPeriod === "none"
                ? null
                : (form.collectionDifficulty ?? null),
          },
          collection_actionable_from_day: {
            should_change: true,
            value:
              form.collectionPeriod === "none"
                ? null
                : form.collectionActionableFromDay === undefined ||
                    form.collectionActionableFromDay === ""
                  ? null
                  : parseInt(form.collectionActionableFromDay),
          },
          collection_actionable_from_month: {
            should_change: true,
            value:
              form.collectionPeriod === "none"
                ? null
                : form.collectionActionableFromMonth === undefined ||
                    form.collectionActionableFromMonth === ""
                  ? null
                  : parseInt(form.collectionActionableFromMonth),
          },
          collection_due_at_day: {
            should_change: true,
            value:
              form.collectionPeriod === "none"
                ? null
                : form.collectionDueAtDay === undefined ||
                    form.collectionDueAtDay === ""
                  ? null
                  : parseInt(form.collectionDueAtDay),
          },
          collection_due_at_month: {
            should_change: true,
            value:
              form.collectionPeriod === "none"
                ? null
                : form.collectionDueAtMonth === undefined ||
                    form.collectionDueAtMonth === ""
                  ? null
                  : parseInt(form.collectionDueAtMonth),
          },
          ...schedulingParamsUpdateArgs(form),
        });

        return redirect(`/app/workspace/apps/metrics/${id}`);
      }

      case "regen": {
        await apiClient.metrics.metricRegen({
          ref_id: id,
        });

        return redirect(`/app/workspace/apps/metrics/${id}/details`);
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

        return redirect(`/app/workspace/apps/metrics/${id}/details`);
      }

      default:
        throw new Response("Bad Intent", { status: 400 });
    }
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export default function MetricDetails() {
  const { id } = useParams();
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const actionData = useActionData<typeof action>();
  const navigation = useNavigation();
  const topLevelInfo = useContext(TopLevelInfoContext);
  const isBigScreen = useBigScreen();

  const inputsEnabled =
    navigation.state === "idle" &&
    !loaderData.metric.archived &&
    accessStatusAllowsWriterOrAbove(loaderData.accessStatus);

  const sortedCollectionTasks = loaderData.collectionTasks
    ? sortInboxTasksNaturally(loaderData.collectionTasks, {
        dueDateAscending: false,
      })
    : undefined;

  const cardActionFetcher = useFetcher();

  function handleCardMarkDone(it: InboxTask) {
    cardActionFetcher.submit(
      {
        id: it.ref_id,
        status: InboxTaskStatus.DONE,
      },
      {
        method: "post",
        action: "/app/workspace/core/inbox-tasks/update-status-and-eisen",
      },
    );
  }

  function handleCardMarkNotDone(it: InboxTask) {
    cardActionFetcher.submit(
      {
        id: it.ref_id,
        status: InboxTaskStatus.NOT_DONE,
      },
      {
        method: "post",
        action: "/app/workspace/core/inbox-tasks/update-status-and-eisen",
      },
    );
  }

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
      <StrataSection
        id="metric-properties-section"
        fixed
        title="Properties"
        actions={
          <SectionActions
            id="metric-properties"
            topLevelInfo={topLevelInfo}
            inputsEnabled={inputsEnabled}
            actions={[
              ActionSingle({
                id: "metric-update",
                text: "Save",
                value: "update",
                highlight: true,
              }),
              ActionSingle({
                id: "metric-regen",
                text: "Regen",
                value: "regen",
                highlight: false,
              }),
            ]}
          />
        }
      >
        <Stack direction={isBigScreen ? "row" : "column"} spacing={1.25}>
          <FormControl fullWidth sx={{ flexGrow: 3 }}>
            <InputLabel htmlFor="name-input" id="name">
              Name
            </InputLabel>
            <OutlinedInput
              id="name-input"
              label="Name"
              name="name"
              readOnly={!inputsEnabled}
              disabled={!inputsEnabled}
              defaultValue={loaderData.metric.name}
            />
            <FieldError actionResult={actionData} fieldName="/name" />
          </FormControl>

          <FormControl fullWidth sx={{ flexGrow: 2, minWidth: 0 }}>
            <TagsEditor
              name="tags"
              label={null}
              aloneOnLine={!isBigScreen}
              allTags={loaderData.allTags}
              defaultValue={loaderData.tags.map((tag) => tag.ref_id)}
              inputsEnabled={inputsEnabled}
              entityOwnerRefId={loaderData.owner?.ref_id}
              owner={entityLinkStd(
                NamedEntityTag.METRIC,
                loaderData.metric.ref_id,
              )}
            />
          </FormControl>

          <FormControl sx={{ flexGrow: 1 }}>
            <IsKeySelect
              name="isKey"
              defaultValue={loaderData.metric.is_key}
              inputsEnabled={inputsEnabled}
            />
            <FieldError actionResult={actionData} fieldName="/is_key" />
          </FormControl>
        </Stack>

        <FormControl fullWidth>
          <InputLabel htmlFor="icon-input" id="icon">
            Icon
          </InputLabel>
          <IconSelector
            readOnly={!inputsEnabled}
            defaultIcon={loaderData.metric.icon}
          />
          <FieldError actionResult={actionData} fieldName="/icon" />
        </FormControl>

        <FormControl fullWidth>
          <FormLabel id="metricDirection">Direction</FormLabel>
          <MetricDirectionSelect
            name="metricDirection"
            defaultValue={loaderData.metric.metric_direction}
            inputsEnabled={inputsEnabled}
          />
          <FieldError actionResult={actionData} fieldName="/metric_direction" />
        </FormControl>

        <StandardDivider title="Collection" size="large" />

        <RecurringTaskGenParamsBlock
          namePrefix="collection"
          fieldsPrefix="collection"
          allowNonePeriod
          period={loaderData.metric.collection_params?.period || "none"}
          eisen={loaderData.metric.collection_params?.eisen}
          difficulty={loaderData.metric.collection_params?.difficulty}
          actionableFromDay={
            loaderData.metric.collection_params?.actionable_from_day
          }
          actionableFromMonth={
            loaderData.metric.collection_params?.actionable_from_month
          }
          dueAtDay={loaderData.metric.collection_params?.due_at_day}
          dueAtMonth={loaderData.metric.collection_params?.due_at_month}
          inputsEnabled={inputsEnabled}
          actionData={actionData}
        />

        <SchedulingParamsBlock
          inputsEnabled={inputsEnabled}
          schedulingParams={loaderData.metric.scheduling_params}
          actionData={actionData}
        />
      </StrataSection>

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
        items={sortedCollectionTasks?.length ?? 0}
        split={{ size: 2 }}
        title="Collection Tasks"
      >
        {sortedCollectionTasks && (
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
            onCardMarkDone={handleCardMarkDone}
            onCardMarkNotDone={handleCardMarkNotDone}
          />
        )}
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
