import { Contact, NamedEntityTag, Tag } from "@jupiter/webapi-client";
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
import { parseForm, parseParams } from "zodix";

import { EntityNoteEditor } from "#/core/infra/component/entity-note-editor";
import { makeLeafErrorBoundary } from "#/core/infra/component/error-boundary";
import { GlobalError } from "#/core/infra/component/errors";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
import {
  ActionSingle,
  SectionActions,
} from "#/core/infra/component/section-actions";
import { StrataSection } from "#/core/infra/component/strata-section";
import { MetricEntryInlineEditor } from "#/core/apps/metrics/sub/entry/component/inline-editor";
import {
  MetricEntryRowFormSchema,
  metricEntryRowUpdateArgs,
} from "#/core/apps/metrics/sub/entry/inline-rows";
import { noErrorNoData, noErrorSomeData } from "#/core/infra/action-result";
import { noteStdOwner } from "#/core/common/sub/notes/note-std-owner";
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
  entryId: z.string(),
});

const UpdateFormSchema = z.discriminatedUnion("intent", [
  z.object({
    intent: z.literal("create-note"),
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
  strata: { size: "M" } satisfies StrataHandle,
  label: strataEntityLabel("Entry"),
};

export async function loader({ request, params }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { entryId } = parseParams(params, ParamsSchema);

  try {
    const [allTags, allContacts, result] = await Promise.all([
      apiClient.tags.tagFind({
        allow_archived: false,
      }),
      apiClient.contacts.contactFind({
        allow_archived: false,
      }),
      apiClient.metrics.metricEntryLoad({
        ref_id: entryId,
        allow_archived: true,
      }),
    ]);

    return {
      metricEntry: result.metric_entry,
      note: result.note ?? null,
      tags: result.tags,
      contacts: result.contacts,
      allTags: allTags.tags as Array<Tag>,
      allContacts: allContacts.contacts as Array<Contact>,
      publishEntity: result.publish_entity ?? null,
    };
  } catch (error) {
    handleLoaderApiError(error);
  }
}

export async function action({ request, params }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id, entryId } = parseParams(params, ParamsSchema);
  const intent = (await request.clone().formData()).get("intent");

  // One row of the inline editor (ADR 0029): only its fields change, and the
  // page stays where it is.
  if (intent === "row") {
    try {
      const row = await parseForm(request, MetricEntryRowFormSchema);
      const result = await apiClient.metrics.metricEntryUpdate(
        metricEntryRowUpdateArgs(entryId, row),
      );
      return noErrorSomeData({
        updated_metric_entry: result.updated_metric_entry,
      });
    } catch (error) {
      return handleActionApiError(error);
    }
  }

  const form = await parseForm(request, UpdateFormSchema);

  try {
    switch (form.intent) {
      case "create-note": {
        await apiClient.notes.noteCreate({
          owner: noteStdOwner(NamedEntityTag.METRIC_ENTRY, entryId),
          content: [],
        });

        // Stays on the page: the layout in its URL is left as it is.
        return noErrorNoData();
      }

      case "archive": {
        await apiClient.metrics.metricEntryArchive({
          ref_id: entryId,
        });

        return redirect(`/app/workspace/apps/metrics/${id}`);
      }

      case "remove": {
        await apiClient.metrics.metricEntryRemove({
          ref_id: entryId,
        });

        return redirect(`/app/workspace/apps/metrics/${id}`);
      }

      case "create-publish": {
        await apiClient.publish.publishEntityCreate({
          owner: form.publishOwner,
        });

        // Stays on the page: the layout in its URL is left as it is.
        return noErrorNoData();
      }

      case "activate-publish": {
        await apiClient.publish.publishEntityActivate({
          ref_id: form.publishEntityRefId,
        });

        // Stays on the page: the layout in its URL is left as it is.
        return noErrorNoData();
      }

      case "to-draft-publish": {
        await apiClient.publish.publishEntityToDraft({
          ref_id: form.publishEntityRefId,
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
// loaded again after (ADR 0029).
export const shouldRevalidate: ShouldRevalidateFunction = (args) => {
  if (args.formData?.get("intent") === "row") {
    return false;
  }
  return standardShouldRevalidate(args);
};

export default function MetricEntry() {
  const { id, entryId } = useParams();
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const actionData = useActionData<typeof action>();
  const navigation = useNavigation();
  const topLevelInfo = useContext(TopLevelInfoContext);

  const inputsEnabled =
    navigation.state === "idle" && !loaderData.metricEntry.archived;

  return (
    <EntityPanel
      kind="leaf"
      sectionsPanelId="metric-entry"
      key={`metric-${id}/entry-${entryId}`}
      entityType={NamedEntityTag.METRIC_ENTRY}
      entityRefId={loaderData.metricEntry.ref_id}
      fakeKey={`metric-${id}/entry-${entryId}`}
      showArchiveAndRemoveButton
      inputsEnabled={inputsEnabled}
      entityArchived={loaderData.metricEntry.archived}
      returnLocation={`/app/workspace/apps/metrics/${id}`}
      publishable
      publishEntity={loaderData.publishEntity ?? undefined}
    >
      <GlobalError actionResult={actionData} />
      <MetricEntryInlineEditor
        action={`/app/workspace/apps/metrics/${id}/entries/${entryId}`}
        metricEntry={loaderData.metricEntry}
        tags={loaderData.tags}
        contacts={loaderData.contacts}
        allTags={loaderData.allTags}
        allContacts={loaderData.allContacts}
        inputsEnabled={inputsEnabled}
        topLevelInfo={topLevelInfo}
      />

      <StrataSection
        id="metric-entry-note-section"
        items={loaderData.note ? 1 : 0}
        title="Note"
        actions={
          loaderData.note !== null ? undefined : (
            <SectionActions
              id="metric-entry-note"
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
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  "/app/workspace/apps/metrics",
  ParamsSchema,
  {
    notFound: (params) =>
      `Could not find entry ${params.entryId} in metric ${params.id}!`,
    error: (params) =>
      `There was an error loading entry ${params.entryId} in metric ${params.id}! Please try again!`,
  },
);
