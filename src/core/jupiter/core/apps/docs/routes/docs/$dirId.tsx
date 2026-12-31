import {
  ApiError,
  DocsHelpSubject,
  NamedEntityTag,
  type ApiClient,
  type DirLoadResultEntry,
  type DocsFindSharedDirEntry,
  type DocsFindSharedDocEntry,
} from "@jupiter/webapi-client";
import type {
  ActionFunctionArgs,
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { redirect, useNavigation } from "react-router";
import {
  CreateNewFolder as CreateNewFolderIcon,
  Group as GroupIcon,
  Settings as SettingsIcon,
} from "@mui/icons-material";
import { Alert, AlertTitle, Box } from "@mui/material";
import { useContext, useMemo } from "react";
import { z } from "zod";
import { parseForm, parseParams } from "zodix";

import { DocsLinkRow, DocsRow } from "#/core/apps/docs/component/docs-row";
import {
  DOCS_SORT_OPTIONS,
  DocsSortOrder,
  sortDocsBy,
} from "#/core/apps/docs/docs-sort-order";
import { isDirRoot } from "#/core/apps/docs/sub/dir/root";
import { EntityNoNothingCard } from "#/core/infra/component/entity-no-nothing-card";
import { EntityLink } from "#/core/infra/component/entity-card";
import { EntityStack } from "#/core/infra/component/entity-stack";
import { makeTrunkErrorBoundary } from "#/core/infra/component/error-boundary";
import { NestingAwareBlock } from "#/core/infra/component/layout/nesting-aware-block";
import { NestedOutlet } from "#/core/infra/component/layout/nested-outlet";
import { useOpenDefaultBranch } from "#/core/infra/component/layout/use-open-default-branch";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import {
  FilterFewOptionsCompact,
  FilterManyOptions,
  NavSingle,
  SectionActions,
} from "#/core/infra/component/section-actions";
import { SectionCard } from "#/core/infra/component/section-card";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
import {
  accessStatusAllowsWriterOrAbove,
  accessStatusIsOwner,
} from "#/core/common/sub/access/access-level";
import {
  isUserNotAllowedAccessToEntityApiError,
  USER_NOT_ALLOWED_ACCESS_TO_ENTITY_LABEL,
} from "#/core/infra/errors";
import { handleLoaderApiError } from "#/core/infra/errors.server";
import { standardShouldRevalidate } from "#/core/infra/should-revalidate";
import { useLoaderDataSafeForAnimation } from "#/core/infra/component/use-loader-data-for-animation";
import { getLoggedInApiClient } from "#/core/infra/api-clients.server";
import { openDefaultBranch } from "#/core/infra/open-default-branch.server";
import { passesFilter, readSectionFilters } from "#/core/infra/section-filters";
import { useSectionFilters } from "#/core/infra/component/use-section-filter";
import type { StrataHandle } from "#/core/infra/strata/strata-handle";
import { strataEntityLabel } from "#/core/infra/strata/strata-entity-label";

const ParamsSchema = z.object({
  dirId: z.string(),
});

const UpdateFormSchema = z.discriminatedUnion("intent", [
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
  displayType: DisplayType.TRUNK,
  strata: { size: "S", grow: true } satisfies StrataHandle,
  label: strataEntityLabel("Directory"),
};

export async function loader({ request, params }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { dirId } = parseParams(params, ParamsSchema);

  const folder = await loadFolder(apiClient, dirId);

  const { sort } = readSectionFilters(
    new URL(request.url).searchParams,
    PANEL_ID,
    FILTERS,
  );
  await openDefaultBranch(request, apiClient, folderPath(dirId), () =>
    firstDocPath(dirId, folder.dirLoad?.entries ?? [], sort),
  );

  return folder;
}

async function loadFolder(apiClient: ApiClient, dirId: string) {
  try {
    try {
      const [dirLoad, allTags] = await Promise.all([
        apiClient.docs.dirLoad({
          ref_id: dirId,
          allow_archived: false,
          filter_ref_ids: null,
        }),
        apiClient.tags.tagFind({
          allow_archived: false,
        }),
      ]);

      // Only the viewer's own root folder should list cross-tree shares.
      const showSharedWithMe =
        isDirRoot(dirLoad.dir) &&
        accessStatusIsOwner(dirLoad.access_status ?? null);
      const shared = showSharedWithMe
        ? await apiClient.docs.docsFindShared({
            allow_archived: false,
          })
        : null;

      return {
        dirId,
        parentAccessDenied: false as const,
        dirLoad,
        allTags: allTags.tags,
        publishEntity: dirLoad.publish_entity ?? null,
        owner: dirLoad.owner,
        accessStatus: dirLoad.access_status ?? null,
        showSharedWithMe,
        sharedDirs: shared?.dirs ?? [],
        sharedDocs: shared?.docs ?? [],
      };
    } catch (error) {
      // Shared docs nest under their parent folder URL. Soft-fail the trunk so a
      // granted doc leaf can still mount when the parent directory is not shared.
      if (
        error instanceof ApiError &&
        isUserNotAllowedAccessToEntityApiError(error)
      ) {
        const allTags = await apiClient.tags.tagFind({
          allow_archived: false,
        });
        return {
          dirId,
          parentAccessDenied: true as const,
          dirLoad: null,
          allTags: allTags.tags,
          publishEntity: null,
          owner: null,
          accessStatus: null,
          showSharedWithMe: false,
          sharedDirs: [],
          sharedDocs: [],
        };
      }
      throw error;
    }
  } catch (error) {
    handleLoaderApiError(error);
  }
}

export async function action({ request, params }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { dirId } = parseParams(params, ParamsSchema);
  const form = await parseForm(request, UpdateFormSchema);

  switch (form.intent) {
    case "create-publish": {
      await apiClient.publish.publishEntityCreate({
        owner: form.publishOwner,
      });
      break;
    }
    case "activate-publish": {
      await apiClient.publish.publishEntityActivate({
        ref_id: form.publishEntityRefId,
      });
      break;
    }
    case "to-draft-publish": {
      await apiClient.publish.publishEntityToDraft({
        ref_id: form.publishEntityRefId,
      });
      break;
    }
  }

  return redirect(`/app/workspace/apps/docs/${dirId}`);
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

const PANEL_ID = "docs";

const FILTERS = z.object({
  tags: z.array(z.string()).default([]),
  sort: z.nativeEnum(DocsSortOrder).default(DocsSortOrder.MODIFIED_DESC),
});

function folderPath(dirId: string): string {
  return `/app/workspace/apps/docs/${dirId}`;
}

/** Where the first doc of the folder is, in the order the list shows them. */
function firstDocPath(
  dirId: string,
  entries: DirLoadResultEntry[],
  order: DocsSortOrder,
): string | undefined {
  const first = sortDocsBy(entries, order, (entry) => entry.doc)[0];
  return first === undefined
    ? undefined
    : `${folderPath(dirId)}/doc/${first.doc.ref_id}`;
}

export default function DocsInFolder() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const navigation = useNavigation();
  const topLevelInfo = useContext(TopLevelInfoContext);

  const [{ tags: selectedTagsRefId, sort: sortOrder }, setFilters] =
    useSectionFilters(PANEL_ID, FILTERS);

  // The loader gives no folder when the user may not see it.
  const dirLoad = loaderData.dirLoad;

  const sortedFilteredSubdirs = useMemo(
    () =>
      sortDocsBy(
        (dirLoad?.subdirs ?? []).filter((entry) =>
          passesFilter(selectedTagsRefId, entry.tags),
        ),
        sortOrder,
        (entry) => entry.dir,
      ),
    [dirLoad, selectedTagsRefId, sortOrder],
  );

  const sortedFilteredEntries = useMemo(
    () =>
      sortDocsBy(
        (dirLoad?.entries ?? []).filter((entry) =>
          passesFilter(selectedTagsRefId, entry.tags),
        ),
        sortOrder,
        (entry) => entry.doc,
      ),
    [dirLoad, selectedTagsRefId, sortOrder],
  );

  useOpenDefaultBranch(
    firstDocPath(loaderData.dirId, dirLoad?.entries ?? [], sortOrder),
  );

  if (dirLoad === null) {
    return (
      <EntityPanel
        kind="trunk"
        key={`docs-dir-${loaderData.dirId}-access-denied`}
        returnLocation="/app/workspace"
      >
        <NestingAwareBlock>
          <Alert severity="warning">
            <AlertTitle>Access Denied</AlertTitle>
            {USER_NOT_ALLOWED_ACCESS_TO_ENTITY_LABEL}
            <Box sx={{ mt: 1 }}>
              <EntityLink
                to="/app/workspace/apps/docs/root-redirect"
                singleLine
              >
                My docs
              </EntityLink>
            </Box>
          </Alert>
        </NestingAwareBlock>
        <NestedOutlet />
      </EntityPanel>
    );
  }

  const dirId = dirLoad.dir.ref_id;
  const inputsEnabled =
    navigation.state === "idle" &&
    accessStatusAllowsWriterOrAbove(loaderData.accessStatus);

  const parentDir = dirLoad.parent_dir;
  const showParentLink =
    parentDir != null && dirLoad.parent_dir_access_status != null;
  const parentHref =
    parentDir != null
      ? `/app/workspace/apps/docs/${parentDir.ref_id}`
      : "/app/workspace/apps/docs";
  const showOwnRootLink = !accessStatusIsOwner(loaderData.accessStatus);

  const showSharedWithMe = loaderData.showSharedWithMe;
  const sharedDirs = loaderData.sharedDirs;
  const sharedDocs = loaderData.sharedDocs;
  const hasSharedEntries = sharedDirs.length > 0 || sharedDocs.length > 0;
  const listIsEmpty =
    sortedFilteredSubdirs.length === 0 &&
    sortedFilteredEntries.length === 0 &&
    !(showSharedWithMe && hasSharedEntries);

  return (
    <EntityPanel
      kind="trunk"
      key={`docs-dir-${dirId}`}
      returnLocation="/app/workspace"
      forgetReturnLocation="/app/workspace/apps/docs/root-redirect"
      entityType={NamedEntityTag.DIR}
      entityRefId={dirId}
      inputsEnabled={inputsEnabled}
      publishable
      publishEntity={loaderData.publishEntity ?? undefined}
      accessable
      accessOwner={loaderData.owner ?? undefined}
      accessStatus={loaderData.accessStatus}
      actions={
        <SectionActions
          id="docs-actions"
          topLevelInfo={topLevelInfo}
          inputsEnabled={inputsEnabled}
          actions={[
            NavSingle({
              id: "trunk-new-leaf-entity",
              text: "New Doc",
              link: `/app/workspace/apps/docs/${dirId}/doc/new`,
              disabled: !inputsEnabled,
            }),
            NavSingle({
              id: "docs-new-folder",
              text: "New Folder",
              link: `/app/workspace/apps/docs/${dirId}/new`,
              icon: <CreateNewFolderIcon />,
              disabled: !inputsEnabled,
            }),
            ...(!isDirRoot(dirLoad.dir)
              ? [
                  NavSingle({
                    id: "docs-folder-settings",
                    text: "Settings",
                    link: `/app/workspace/apps/docs/${dirId}/settings`,
                    icon: <SettingsIcon />,
                  }),
                ]
              : []),
            FilterFewOptionsCompact(
              "Sort",
              sortOrder,
              DOCS_SORT_OPTIONS,
              (sort) => setFilters({ sort }),
            ),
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
        {listIsEmpty && !showParentLink && (
          <EntityNoNothingCard
            title="You Have To Start Somewhere"
            message="There are no folders or docs to show here. Use the + button for a new doc or New Folder in the actions bar."
            newEntityLocations={`/app/workspace/apps/docs/${dirId}/doc/new`}
            helpSubject={DocsHelpSubject.DOCS}
          />
        )}

        {/* A section of the list, not the page's own card: it keeps its title. */}
        {showSharedWithMe && hasSharedEntries && (
          <SectionCard
            id="docs-shared-with-me"
            title="Shared with me"
            lends={false}
          >
            <EntityStack>
              {sharedDirs.map((entry: DocsFindSharedDirEntry) => (
                <DocsRow
                  key={`shared-dir-${entry.dir.ref_id}`}
                  entityId={`dir-${entry.dir.ref_id}`}
                  to={`/app/workspace/apps/docs/${entry.dir.ref_id}`}
                  item={entry.dir}
                  isDir
                  owner={entry.owner}
                  tags={entry.tags}
                />
              ))}
              {sharedDocs.map((entry: DocsFindSharedDocEntry) => (
                <DocsRow
                  key={`shared-doc-${entry.doc.ref_id}`}
                  entityId={`doc-${entry.doc.ref_id}`}
                  to={`/app/workspace/apps/docs/${entry.doc.parent_dir_ref_id}/doc/${entry.doc.ref_id}`}
                  item={entry.doc}
                  owner={entry.owner}
                  tags={entry.tags}
                  note={entry.note}
                />
              ))}
            </EntityStack>
          </SectionCard>
        )}

        <EntityStack>
          {showOwnRootLink && (
            <DocsLinkRow
              entityId="docs-own-root"
              to="/app/workspace/apps/docs/root-redirect"
              label="My docs"
              glyph={<GroupIcon fontSize="small" color="action" />}
            />
          )}
          {showParentLink && (
            <DocsLinkRow entityId="docs-parent" to={parentHref} label=".." />
          )}
          {sortedFilteredSubdirs.map((entry) => (
            <DocsRow
              key={`dir-${entry.dir.ref_id}`}
              entityId={`dir-${entry.dir.ref_id}`}
              to={`/app/workspace/apps/docs/${entry.dir.ref_id}`}
              item={entry.dir}
              isDir
              owner={entry.owner}
              tags={entry.tags}
            />
          ))}
          {sortedFilteredEntries.map((entry) => (
            <DocsRow
              key={`doc-${entry.doc.ref_id}`}
              entityId={`doc-${entry.doc.ref_id}`}
              to={`/app/workspace/apps/docs/${dirId}/doc/${entry.doc.ref_id}`}
              item={entry.doc}
              owner={entry.owner}
              tags={entry.tags}
              note={entry.note}
            />
          ))}
        </EntityStack>
      </NestingAwareBlock>
      <NestedOutlet />
    </EntityPanel>
  );
}

export const ErrorBoundary = makeTrunkErrorBoundary("/app/workspace", {
  error: () => `There was an error loading the docs! Please try again!`,
});
