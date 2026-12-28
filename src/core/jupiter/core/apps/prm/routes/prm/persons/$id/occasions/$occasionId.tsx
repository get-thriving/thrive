import { NamedEntityTag } from "@jupiter/webapi-client";
import type {
  ActionFunctionArgs,
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { redirect, useActionData, useNavigation } from "react-router";
import { useContext } from "react";
import { z } from "zod";
import { parseForm, parseParams } from "zodix";

import { OccasionInlineEditor } from "#/core/apps/prm/sub/person/sub/occasion/component/inline-editor";
import type { OccasionRow } from "#/core/apps/prm/sub/person/sub/occasion/inline-rows";
import {
  OccasionRowFormSchema,
  SYNCED_OCCASION_ROWS,
  occasionRowUpdateArgs,
} from "#/core/apps/prm/sub/person/sub/occasion/inline-rows";
import {
  occasionPutBackUpdateArgs,
  occasionSyncChanges,
} from "#/core/apps/prm/sub/person/sub/occasion/sync-changes";
import { SyncSection } from "#/core/common/component/sync-section";
import { noErrorNoData, noErrorSomeData } from "#/core/infra/action-result";
import { makeLeafErrorBoundary } from "#/core/infra/component/error-boundary";
import { GlobalError } from "#/core/infra/component/errors";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
import {
  handleActionApiError,
  handleLoaderApiError,
} from "#/core/infra/errors.server";
import { useLoaderDataSafeForAnimation } from "#/core/infra/component/use-loader-data-for-animation";
import { standardShouldRevalidate } from "#/core/infra/should-revalidate";
import { getLoggedInApiClient } from "#/core/infra/api-clients.server";
import { strataEntityLabel } from "#/core/infra/strata/strata-entity-label";

const ParamsSchema = z.object({
  id: z.string(),
  occasionId: z.string(),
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
]);

export const handle = {
  displayType: DisplayType.LEAFLET,
  label: strataEntityLabel("Occasion"),
};

export async function loader({ request, params }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { occasionId } = parseParams(params, ParamsSchema);

  try {
    const allTags = await apiClient.tags.tagFind({
      allow_archived: false,
    });

    const result = await apiClient.prm.occasionLoad({
      ref_id: occasionId,
      allow_archived: true,
    });

    return {
      occasion: result.occasion,
      tags: result.tags,
      allTags: allTags.tags,
    };
  } catch (error) {
    handleLoaderApiError(error);
  }
}

export async function action({ request, params }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id: personId, occasionId } = parseParams(params, ParamsSchema);
  const intent = (await request.clone().formData()).get("intent");

  // One row of the inline editor (ADR 0029): only its fields change, the
  // occasion's tasks are left for a sync, and the page stays where it is.
  if (intent === "row") {
    try {
      const row = await parseForm(request, OccasionRowFormSchema);
      const result = await apiClient.prm.occasionUpdate(
        occasionRowUpdateArgs(occasionId, row),
      );
      return noErrorSomeData({ updated_occasion: result.updated_occasion });
    } catch (error) {
      return handleActionApiError(error);
    }
  }

  const form = await parseForm(request, UpdateFormSchema);

  try {
    switch (form.intent) {
      case "gen": {
        // An occasion's tasks are its person's to make.
        await apiClient.prm.personRegen({ ref_id: personId });

        // Stays on the page: the layout in its URL is left as it is.
        return noErrorNoData();
      }

      case "put-back": {
        // What the occasion's tasks were made from: it is in sync once more.
        const { occasion } = await apiClient.prm.occasionLoad({
          ref_id: occasionId,
          allow_archived: false,
        });
        await apiClient.prm.occasionUpdate(occasionPutBackUpdateArgs(occasion));

        // Stays on the page: the layout in its URL is left as it is.
        return noErrorNoData();
      }

      case "archive": {
        await apiClient.prm.occasionArchive({
          ref_id: occasionId,
        });
        return redirect(`/app/workspace/apps/prm/persons/${personId}`);
      }

      case "remove": {
        await apiClient.prm.occasionRemove({
          ref_id: occasionId,
        });
        return redirect(`/app/workspace/apps/prm/persons/${personId}`);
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
    const row = args.formData.get("row") as OccasionRow | null;
    if (row === null || !SYNCED_OCCASION_ROWS.has(row)) {
      return false;
    }
  }
  return standardShouldRevalidate(args);
};

export default function OccasionView() {
  const { occasion, tags, allTags } =
    useLoaderDataSafeForAnimation<typeof loader>();
  const actionData = useActionData<typeof action>();
  const navigation = useNavigation();
  const topLevelInfo = useContext(TopLevelInfoContext);

  const inputsEnabled = navigation.state === "idle" && !occasion.archived;

  return (
    <EntityPanel
      kind="leaflet"
      key={`occasion-${occasion.ref_id}`}
      entityType={NamedEntityTag.OCCASION}
      entityRefId={occasion.ref_id}
      fakeKey={`occasion-${occasion.ref_id}`}
      showArchiveAndRemoveButton
      inputsEnabled={inputsEnabled}
      entityArchived={occasion.archived}
      returnLocation={`/app/workspace/apps/prm/persons/${occasion.person_ref_id}`}
    >
      <GlobalError actionResult={actionData} />
      <OccasionInlineEditor
        action={`/app/workspace/apps/prm/persons/${occasion.person_ref_id}/occasions/${occasion.ref_id}`}
        topLevelInfo={topLevelInfo}
        occasion={occasion}
        tags={tags}
        allTags={allTags}
        inputsEnabled={inputsEnabled}
      />

      <SyncSection
        kind="occasion"
        noun="occasion"
        topLevelInfo={topLevelInfo}
        inputsEnabled={inputsEnabled}
        pendingSince={occasion.sync_pending_since ?? null}
        changes={occasionSyncChanges(occasion)}
      />
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary("../../..", ParamsSchema, {
  notFound: (params) => `Could not find occasion #${params.occasionId}!`,
  error: (params) =>
    `There was an error loading occasion #${params.occasionId}! Please try again!`,
});
