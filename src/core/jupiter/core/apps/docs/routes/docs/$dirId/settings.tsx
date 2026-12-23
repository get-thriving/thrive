import { NamedEntityTag } from "@jupiter/webapi-client";
import {
  FormControl,
  InputLabel,
  OutlinedInput,
  Stack,
  Typography,
} from "@mui/material";
import type {
  ActionFunctionArgs,
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { redirect, useActionData, useNavigation } from "react-router";
import { useContext } from "react";
import { z } from "zod";
import { parseForm, parseParams } from "zodix";

import { entityLinkStd } from "#/core/common/entity-link";
import { TagsEditor } from "#/core/common/sub/tags/component/tags-editor";
import { DirSelect } from "#/core/apps/docs/sub/dir/component/select";
import { isDirRoot } from "#/core/apps/docs/sub/dir/root";
import { makeLeafErrorBoundary } from "#/core/infra/component/error-boundary";
import { FieldError, GlobalError } from "#/core/infra/component/errors";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import { SectionCard } from "#/core/infra/component/section-card";
import {
  ActionSingle,
  SectionActions,
} from "#/core/infra/component/section-actions";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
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

const UpdateFormSchema = z.discriminatedUnion("intent", [
  z.object({
    intent: z.literal("update"),
    name: z.string(),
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
  const form = await parseForm(request, UpdateFormSchema);

  try {
    switch (form.intent) {
      case "update": {
        const dirLoad = await apiClient.docs.dirLoad({
          ref_id: dirId,
          allow_archived: false,
          filter_ref_ids: null,
        });

        if (isDirRoot(dirLoad.dir)) {
          return redirect(`/app/workspace/apps/docs/${dirId}/settings`);
        }

        const parentChanged =
          form.parent_dir_ref_id !== dirLoad.dir.parent_dir_ref_id;

        await apiClient.docs.dirUpdate({
          ref_id: dirId,
          name: {
            should_change: true,
            value: form.name,
          },
          parent_dir_ref_id: parentChanged
            ? {
                should_change: true,
                value: form.parent_dir_ref_id,
              }
            : { should_change: false },
        });

        return redirect(`/app/workspace/apps/docs/${dirId}`);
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

export default function DirFolderSettings() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const actionData = useActionData<typeof action>();
  const navigation = useNavigation();
  const topLevelInfo = useContext(TopLevelInfoContext);
  const inputsEnabled =
    navigation.state === "idle" &&
    accessStatusAllowsWriterOrAbove(loaderData.accessStatus);
  const isRoot = isDirRoot(loaderData.dir);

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

      <SectionCard
        title="Folder"
        actions={
          !isRoot ? (
            <SectionActions
              id="docs-dir-settings-save"
              topLevelInfo={topLevelInfo}
              inputsEnabled={inputsEnabled}
              actions={[
                ActionSingle({
                  id: "docs-dir-settings-save",
                  text: "Save",
                  value: "update",
                  highlight: true,
                }),
              ]}
            />
          ) : undefined
        }
      >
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
          <FormControl fullWidth>
            <InputLabel htmlFor="name-input" id="docs-dir-settings-name">
              Name
            </InputLabel>
            <OutlinedInput
              id="name-input"
              label="Name"
              name="name"
              defaultValue={loaderData.dir.name}
              readOnly={!inputsEnabled || isRoot}
              disabled={!inputsEnabled || isRoot}
              inputProps={{
                "aria-labelledby": "docs-dir-settings-name",
              }}
            />
            {(!inputsEnabled || isRoot) && (
              // A disabled box is not sent, and the save needs the name.
              <input type="hidden" name="name" value={loaderData.dir.name} />
            )}
            <FieldError actionResult={actionData} fieldName="/name" />
          </FormControl>

          {!isRoot && (
            <DirSelect
              name="parent_dir_ref_id"
              label="Parent folder"
              inputsEnabled={inputsEnabled && loaderData.parentDirAccessible}
              disabled={!loaderData.parentDirAccessible}
              allDirs={loaderData.allDirs}
              excludeSubtreeRootRefId={loaderData.dirId}
              defaultValue={loaderData.dir.parent_dir_ref_id ?? undefined}
            />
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
