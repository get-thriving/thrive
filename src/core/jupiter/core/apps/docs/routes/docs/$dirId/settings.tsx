import { NamedEntityTag } from "@jupiter/webapi-client";
import { Stack, Typography } from "@mui/material";
import type {
  ActionFunctionArgs,
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { useActionData, useNavigation } from "react-router";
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
import { TagsEditor } from "#/core/common/sub/tags/component/tags-editor";
import { DirSelect } from "#/core/apps/docs/sub/dir/component/select";
import { isDirRoot } from "#/core/apps/docs/sub/dir/root";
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
  displayType: DisplayType.LEAF,
  label: "Settings",
};

export async function loader({ request, params }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { dirId } = parseParams(params, ParamsSchema);

  try {
    const [dirLoad, findResult, allTags] = await Promise.all([
      apiClient.docs.dirLoad({
        ref_id: dirId,
        allow_archived: false,
        filter_ref_ids: null,
      }),
      apiClient.docs.dirFind({
        allow_archived: false,
        include_tags: true,
      }),
      apiClient.tags.tagFind({
        allow_archived: false,
      }),
    ]);

    const entry = findResult.entries.find((e) => e.dir.ref_id === dirId);
    const allDirsByRefId = new Map(
      findResult.entries.map((e) => [e.dir.ref_id, e.dir]),
    );
    allDirsByRefId.set(dirLoad.dir.ref_id, dirLoad.dir);

    const parentDirAccessible =
      dirLoad.dir.parent_dir_ref_id == null ||
      dirLoad.parent_dir_access_status != null;
    // The parent comes back only when it can be read. One out of reach is
    // shown by its id alone, so the current parent still has its option.
    const parentDirRefId = dirLoad.dir.parent_dir_ref_id;
    if (parentDirRefId != null && !allDirsByRefId.has(parentDirRefId)) {
      allDirsByRefId.set(
        parentDirRefId,
        dirLoad.parent_dir != null
          ? { ...dirLoad.parent_dir, parent_dir_ref_id: null }
          : {
              ...dirLoad.dir,
              ref_id: parentDirRefId,
              name: "Folder (no access)",
              parent_dir_ref_id: null,
            },
      );
    }

    return {
      dir: dirLoad.dir,
      tags: entry?.tags ?? [],
      owner: dirLoad.owner,
      accessStatus: dirLoad.access_status ?? null,
      allDirs: [...allDirsByRefId.values()],
      parentDirAccessible,
      allTags: allTags.tags,
      dirId,
    };
  } catch (error) {
    handleLoaderApiError(error);
  }
}

export async function action({ request, params }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { dirId } = parseParams(params, ParamsSchema);
  const form = await parseForm(request, RowFormSchema);

  try {
    const dirLoad = await apiClient.docs.dirLoad({
      ref_id: dirId,
      allow_archived: false,
      filter_ref_ids: null,
    });

    // The collection's root is neither renamed nor moved.
    if (isDirRoot(dirLoad.dir)) {
      return noErrorNoData();
    }

    await apiClient.docs.dirUpdate({
      ref_id: dirId,
      name:
        form.row === "name"
          ? { should_change: true, value: form.name }
          : { should_change: false },
      parent_dir_ref_id:
        form.row === "parent" &&
        form.parent_dir_ref_id !== dirLoad.dir.parent_dir_ref_id
          ? { should_change: true, value: form.parent_dir_ref_id }
          : { should_change: false },
    });

    return noErrorNoData();
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export default function DirFolderSettings() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const actionData = useActionData<typeof action>();
  const navigation = useNavigation();
  const inputsEnabled =
    navigation.state === "idle" &&
    accessStatusAllowsWriterOrAbove(loaderData.accessStatus);
  const isRoot = isDirRoot(loaderData.dir);
  const rowAction = `/app/workspace/apps/docs/${loaderData.dirId}/settings`;
  const parent = useInlineRow({
    action: rowAction,
    row: "parent",
    saved: loaderData.dir.parent_dir_ref_id ?? "",
    toFields: (value: string) => ({ parent_dir_ref_id: value }),
  });

  return (
    <EntityPanel
      kind="leaf"
      key={`docs-dir-settings-${loaderData.dir.ref_id}`}
      entityType={NamedEntityTag.DIR}
      entityRefId={loaderData.dir.ref_id}
      fakeKey={`docs-dir-settings-${loaderData.dir.ref_id}`}
      returnLocation={`/app/workspace/apps/docs/${loaderData.dirId}`}
      forgetReturnLocation="/app/workspace/apps/docs/root-redirect"
      inputsEnabled={inputsEnabled}
      accessable
      accessOwner={loaderData.owner}
      accessStatus={loaderData.accessStatus}
    >
      <GlobalError actionResult={actionData} />

      <SectionCard title="Folder">
        <Stack spacing={1.25}>
          {isRoot && (
            <Typography
              variant="body2"
              sx={{
                color: "text.secondary",
              }}
            >
              The collection root folder cannot be renamed or moved. You can
              still edit tags below.
            </Typography>
          )}
          <InlineTextRow
            action={rowAction}
            row="name"
            field="name"
            label="Name"
            saved={loaderData.dir.name}
            inputsEnabled={inputsEnabled && !isRoot}
            validate={needsText("A folder needs a name")}
          />

          {!isRoot && (
            <InlineRowField id="parent" label="Parent folder" row={parent}>
              <DirSelect
                name="parent_dir_ref_id"
                label="Parent folder"
                inputsEnabled={inputsEnabled && loaderData.parentDirAccessible}
                disabled={!loaderData.parentDirAccessible}
                allDirs={loaderData.allDirs}
                excludeSubtreeRootRefId={loaderData.dirId}
                value={parent.value}
                onChange={(value) => parent.commit(value)}
              />
            </InlineRowField>
          )}

          <TagsEditor
            name="tags"
            allTags={loaderData.allTags}
            defaultValue={loaderData.tags.map((t) => t.ref_id)}
            inputsEnabled={inputsEnabled}
            owner={entityLinkStd(NamedEntityTag.DIR, loaderData.dir.ref_id)}
            label="Tags"
            aloneOnLine
          />
        </Stack>
      </SectionCard>
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  (params) => `/app/workspace/apps/docs/${params.dirId}`,
  ParamsSchema,
  {
    notFound: () => `Could not find this folder!`,
    error: () =>
      `There was an error loading folder settings! Please try again!`,
  },
);
