import { z } from "zod";
import {
  DocsHelpSubject,
  type DirLoadResult,
  type Tag,
} from "@jupiter/webapi-client";
import { useContext } from "react";

import { DocsLinkRow, DocsRow } from "#/core/apps/docs/component/docs-row";
import {
  DOCS_SORT_OPTIONS,
  DocsSortOrder,
  sortDocsBy,
} from "#/core/apps/docs/docs-sort-order";
import { isDirRoot } from "#/core/apps/docs/sub/dir/root";
import { EntityNoNothingCard } from "#/core/infra/component/entity-no-nothing-card";
import { EntityStack } from "#/core/infra/component/entity-stack";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import { NestedOutlet } from "#/core/infra/component/layout/nested-outlet";
import { NestingAwareBlock } from "#/core/infra/component/layout/nesting-aware-block";
import { SectionCard } from "#/core/infra/component/section-card";
import {
  FilterFewOptionsCompact,
  FilterManyOptions,
  SectionActions,
} from "#/core/infra/component/section-actions";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
import { useSectionFilters } from "#/core/infra/component/use-section-filter";
import { passesFilter } from "#/core/infra/section-filters";

interface PublishedDocDirPanelProps {
  externalId: string;
  publishedRootDirRefId: string;
  dirLoad: DirLoadResult;
  allTags: Tag[];
  /** Left out at the published root, which has no parent to go back to. */
  returnLocation?: string;
}

const PANEL_ID = "published-docs";

const FILTERS = z.object({
  tags: z.array(z.string()).default([]),
  sort: z.nativeEnum(DocsSortOrder).default(DocsSortOrder.MODIFIED_DESC),
});

export function PublishedDocDirPanel(props: PublishedDocDirPanelProps) {
  const topLevelInfo = useContext(TopLevelInfoContext);

  const { dirLoad, externalId, publishedRootDirRefId } = props;
  const dirId = dirLoad.dir.ref_id;
  // No `/publish` prefix: these paths go to `EntityLink`, and the published
  // service carries that prefix as its router basename.
  const basePath = `/doc/dirtree/${externalId}`;

  const [{ tags: selectedTagsRefId, sort: sortOrder }, setFilters] =
    useSectionFilters(PANEL_ID, FILTERS);

  const sortedFilteredSubdirs = sortDocsBy(
    dirLoad.subdirs.filter((entry) =>
      passesFilter(selectedTagsRefId, entry.tags),
    ),
    sortOrder,
    (entry) => entry.dir,
  );

  const sortedFilteredEntries = sortDocsBy(
    dirLoad.entries.filter((entry) =>
      passesFilter(selectedTagsRefId, entry.tags),
    ),
    sortOrder,
    (entry) => entry.doc,
  );

  const showParentLink =
    !isDirRoot(dirLoad.dir) && dirId !== publishedRootDirRefId;
  const parentHref =
    dirLoad.dir.parent_dir_ref_id === publishedRootDirRefId
      ? `${basePath}/${publishedRootDirRefId}`
      : `${basePath}/${dirLoad.dir.parent_dir_ref_id}`;

  const listIsEmpty =
    sortedFilteredSubdirs.length === 0 && sortedFilteredEntries.length === 0;

  return (
    <EntityPanel
      kind="leaf"
      key={`published-docs-dir-${dirId}`}
      fakeKey={`published-docs-dir-${dirId}`}
      inputsEnabled={false}
      entityNotEditable={true}
      disabled={true}
      returnLocation={props.returnLocation}
    >
      <NestingAwareBlock>
        <SectionCard
          title={dirLoad.dir.name}
          actions={
            <SectionActions
              id="published-docs-actions"
              topLevelInfo={topLevelInfo}
              // The only actions are the sort and the tags, which change what
              // the reader sees and nothing of the folder: they are for anyone.
              inputsEnabled={true}
              actions={[
                FilterFewOptionsCompact(
                  "Sort",
                  sortOrder,
                  DOCS_SORT_OPTIONS,
                  (sort) => setFilters({ sort }),
                ),
                FilterManyOptions(
                  "Tags",
                  props.allTags.map((tag) => ({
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
          {listIsEmpty && !showParentLink && (
            <EntityNoNothingCard
              title="Empty Folder"
              message="This published folder has no subfolders or docs to show."
              helpSubject={DocsHelpSubject.DOCS}
            />
          )}

          <EntityStack>
            {showParentLink && (
              <DocsLinkRow entityId="docs-parent" to={parentHref} label=".." />
            )}
            {sortedFilteredSubdirs.map((entry) => (
              <DocsRow
                key={`dir-${entry.dir.ref_id}`}
                entityId={`dir-${entry.dir.ref_id}`}
                to={`${basePath}/${entry.dir.ref_id}`}
                item={entry.dir}
                isDir
                tags={entry.tags}
              />
            ))}
            {sortedFilteredEntries.map((entry) => (
              <DocsRow
                key={`doc-${entry.doc.ref_id}`}
                entityId={`doc-${entry.doc.ref_id}`}
                to={`${basePath}/${dirId}/${entry.doc.ref_id}`}
                item={entry.doc}
                tags={entry.tags}
                note={entry.note}
              />
            ))}
          </EntityStack>
        </SectionCard>
      </NestingAwareBlock>
      <NestedOutlet />
    </EntityPanel>
  );
}
