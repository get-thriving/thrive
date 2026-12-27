import { NamedEntityTag } from "@jupiter/webapi-client";
import { Stack, Typography } from "@mui/material";
import type {
  ActionFunctionArgs,
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { redirect, useActionData, useNavigation } from "react-router";
import { ReasonPhrases, StatusCodes } from "http-status-codes";
import { z } from "zod";
import { parseForm, parseParams } from "zodix";

import { noErrorNoData } from "#/core/infra/action-result";
import { InlineRowField } from "#/core/infra/component/inline-row";
import {
  InlineTextRow,
  needsText,
} from "#/core/infra/component/inline-text-row";
import { useInlineRow } from "#/core/infra/component/use-inline-row";
import { entityLinkStd } from "#/core/common/entity-link";
import { EntityLocationMapSection } from "#/core/common/sub/locations/component/entity-location-map-section";
import { LocationsEditor } from "#/core/common/sub/locations/component/locations-editor";
import { TagsEditor } from "#/core/common/sub/tags/component/tags-editor";
import { DirSelect } from "#/core/apps/docs/sub/dir/component/select";
import { makeLeafErrorBoundary } from "#/core/infra/component/error-boundary";
import { GlobalError } from "#/core/infra/component/errors";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import { SectionCard } from "#/core/infra/component/section-card";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import { accessStatusAllowsWriterOrAbove } from "#/core/common/sub/access/access-level";
import {
  handleActionApiError,
  handleLoaderApiError,
} from "#/core/infra/errors.server";
import { standardShouldRevalidate } from "#/core/infra/should-revalidate";
import { useLoaderDataSafeForAnimation } from "#/core/infra/component/use-loader-data-for-animation";
import { getLoggedInApiClient } from "#/core/infra/api-clients.server";

const ParamsSchema = z.object({
  dirId: z.string(),
  docId: z.string(),
});

// Each row of the inline editor (ADR 0029).
const RowFormSchema = z.discriminatedUnion("row", [
  z.object({
    intent: z.literal("row"),
    row: z.literal("name"),
    name: z.string(),
  }),
  z.object({
    intent: z.literal("row"),
    row: z.literal("parent"),
    parent_dir_ref_id: z.string(),
  }),
]);

export const handle = {
  displayType: DisplayType.LEAFLET,
  label: "Settings",
};

export async function loader({ request, params }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { dirId, docId } = parseParams(params, ParamsSchema);

  try {
    const [docResult, findResult, allTags] = await Promise.all([
      apiClient.docs.docLoad({
        ref_id: docId,
        allow_archived: true,
      }),
      apiClient.docs.dirFind({
        allow_archived: false,
        include_tags: false,
      }),
      apiClient.tags.tagFind({
        allow_archived: false,
      }),
    ]);

    if (docResult.doc.parent_dir_ref_id !== dirId) {
      throw new Response(ReasonPhrases.NOT_FOUND, {
        status: StatusCodes.NOT_FOUND,
        statusText: ReasonPhrases.NOT_FOUND,
      });
    }

    const allDirsByRefId = new Map(
      findResult.entries.map((e) => [e.dir.ref_id, e.dir]),
    );
    const parentDirAccessible = allDirsByRefId.has(
      docResult.doc.parent_dir_ref_id,
    );
    if (!parentDirAccessible) {
      // Keep the current parent displayable when the viewer cannot access that
      // folder (shared doc without parent-dir access). The select is disabled.
      allDirsByRefId.set(docResult.doc.parent_dir_ref_id, {
        ref_id: docResult.doc.parent_dir_ref_id,
        version: 0,
        archived: false,
        created_time: docResult.doc.created_time,
        last_modified_time: docResult.doc.last_modified_time,
        name: "Folder (no access)",
        doc_collection_ref_id: "",
        parent_dir_ref_id: null,
      });
    }

    return {
      doc: docResult.doc,
      tags: docResult.tags,
      location: docResult.location ?? null,
      owner: docResult.owner,
      accessStatus: docResult.access_status ?? null,
      allDirs: [...allDirsByRefId.values()],
      parentDirAccessible,
      allTags: allTags.tags,
      dirId,
      docId,
    };
  } catch (error) {
    handleLoaderApiError(error);
  }
}

export async function action({ request, params }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { dirId, docId } = parseParams(params, ParamsSchema);
  const form = await parseForm(request, RowFormSchema);

  try {
    const docResult = await apiClient.docs.docLoad({
      ref_id: docId,
      allow_archived: true,
    });
    if (docResult.doc.parent_dir_ref_id !== dirId) {
      throw new Response(ReasonPhrases.NOT_FOUND, {
        status: StatusCodes.NOT_FOUND,
        statusText: ReasonPhrases.NOT_FOUND,
      });
    }
    if (docResult.doc.archived) {
      return noErrorNoData();
    }

    const moved =
      form.row === "parent" &&
      form.parent_dir_ref_id !== docResult.doc.parent_dir_ref_id;

    await apiClient.docs.docUpdate({
      ref_id: docId,
      name:
        form.row === "name"
          ? { should_change: true, value: form.name }
          : { should_change: false },
      parent_dir_ref_id: moved
        ? { should_change: true, value: form.parent_dir_ref_id }
        : { should_change: false },
    });

    // A doc's folder is in its address: a move goes to the new one.
    if (moved) {
      return redirect(
        `/app/workspace/apps/docs/${form.parent_dir_ref_id}/doc/${docId}/settings`,
      );
    }
    return noErrorNoData();
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export default function DocSettings() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const actionData = useActionData<typeof action>();
  const navigation = useNavigation();
  const inputsEnabled =
    navigation.state === "idle" &&
    !loaderData.doc.archived &&
    accessStatusAllowsWriterOrAbove(loaderData.accessStatus);
  const rowAction = `/app/workspace/apps/docs/${loaderData.dirId}/doc/${loaderData.doc.ref_id}/settings`;
  const parent = useInlineRow({
    action: rowAction,
    row: "parent",
    saved: loaderData.doc.parent_dir_ref_id,
    toFields: (value: string) => ({ parent_dir_ref_id: value }),
  });

  return (
    <EntityPanel
      kind="leaflet"
      key={`docs-doc-settings-${loaderData.doc.ref_id}`}
      entityType={NamedEntityTag.DOC}
      entityRefId={loaderData.doc.ref_id}
      fakeKey={`docs-doc-settings-${loaderData.doc.ref_id}`}
      returnLocation={`/app/workspace/apps/docs/${loaderData.dirId}/doc/${loaderData.doc.ref_id}`}
      forgetReturnLocation="/app/workspace/apps/docs/root-redirect"
      inputsEnabled={inputsEnabled}
      entityArchived={loaderData.doc.archived}
      accessable
      accessOwner={loaderData.owner}
      accessStatus={loaderData.accessStatus}
    >
      <GlobalError actionResult={actionData} />

      <SectionCard title="Doc">
        <Stack spacing={1.25}>
          {loaderData.doc.archived && (
            <Typography
              variant="body2"
              sx={{
                color: "text.secondary",
              }}
            >
              This doc is archived; settings cannot be edited.
            </Typography>
          )}
          <InlineTextRow
            action={rowAction}
            row="name"
            field="name"
            label="Name"
            saved={loaderData.doc.name}
            inputsEnabled={inputsEnabled}
            validate={needsText("A doc needs a name")}
          />

          <InlineRowField id="parent" label="Folder" row={parent}>
            <DirSelect
              name="parent_dir_ref_id"
              label="Folder"
              inputsEnabled={inputsEnabled && loaderData.parentDirAccessible}
              disabled={!loaderData.parentDirAccessible}
              allDirs={loaderData.allDirs}
              value={parent.value}
              onChange={(value) => parent.commit(value)}
            />
          </InlineRowField>

          <Stack
            direction="row"
            spacing={1}
            sx={{ minWidth: 0, width: "100%" }}
          >
            <TagsEditor
              name="tags"
              allTags={loaderData.allTags}
              defaultValue={loaderData.tags.map((t) => t.ref_id)}
              inputsEnabled={inputsEnabled}
              owner={entityLinkStd(NamedEntityTag.DOC, loaderData.doc.ref_id)}
              label="Tags"
              aloneOnLine
            />
            <LocationsEditor
              name="locations"
              aloneOnLine
              linkedLocation={loaderData.location}
              inputsEnabled={inputsEnabled}
              entityOwnerRefId={loaderData.owner?.ref_id}
              owner={entityLinkStd(NamedEntityTag.DOC, loaderData.doc.ref_id)}
            />
          </Stack>
        </Stack>
      </SectionCard>
      <EntityLocationMapSection
        location={loaderData.location}
        cacheKey="entity-location-map-leaflet"
      />
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  (params) => `/app/workspace/apps/docs/${params.dirId}/doc/${params.docId}`,
  ParamsSchema,
  {
    notFound: (params) => `Could not find doc #${params.docId}!`,
    error: (params) =>
      `There was an error loading doc settings #${params.docId}! Please try again!`,
  },
);
