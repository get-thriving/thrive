import type { Tag } from "@jupiter/webapi-client";

/** How a folder's list of folders and docs is sorted. */
export enum DocsSortOrder {
  CREATED_ASC = "created_asc",
  CREATED_DESC = "created_desc",
  MODIFIED_ASC = "modified_asc",
  MODIFIED_DESC = "modified_desc",
  NAME_ASC = "name_asc",
  NAME_DESC = "name_desc",
}

/** The orders to pick from, as the sort filter shows them. */
export const DOCS_SORT_OPTIONS: Array<{ value: DocsSortOrder; text: string }> =
  [
    { value: DocsSortOrder.CREATED_ASC, text: "Creation date (oldest first)" },
    { value: DocsSortOrder.CREATED_DESC, text: "Creation date (newest first)" },
    { value: DocsSortOrder.MODIFIED_ASC, text: "Last modified (oldest first)" },
    {
      value: DocsSortOrder.MODIFIED_DESC,
      text: "Last modified (newest first)",
    },
    { value: DocsSortOrder.NAME_ASC, text: "Name (A–Z)" },
    { value: DocsSortOrder.NAME_DESC, text: "Name (Z–A)" },
  ];

/** What a folder and a doc have that the list sorts by. */
export interface DocsSortable {
  created_time: string;
  last_modified_time: string;
  name: string;
}

const KEY: Record<DocsSortOrder, [keyof DocsSortable, 1 | -1]> = {
  [DocsSortOrder.CREATED_ASC]: ["created_time", 1],
  [DocsSortOrder.CREATED_DESC]: ["created_time", -1],
  [DocsSortOrder.MODIFIED_ASC]: ["last_modified_time", 1],
  [DocsSortOrder.MODIFIED_DESC]: ["last_modified_time", -1],
  [DocsSortOrder.NAME_ASC]: ["name", 1],
  [DocsSortOrder.NAME_DESC]: ["name", -1],
};

/** The entries in the order picked, by the folder or doc `itemOf` gives. */
export function sortDocsBy<T>(
  entries: Array<T>,
  order: DocsSortOrder,
  itemOf: (entry: T) => DocsSortable,
): Array<T> {
  const [field, direction] = KEY[order];
  return [...entries].sort(
    (a, b) => direction * itemOf(a)[field].localeCompare(itemOf(b)[field]),
  );
}

/** The entries with one of the tags picked, or all of them with none picked. */
export function docsWithTags<T extends { tags: Array<Tag> }>(
  entries: Array<T>,
  tagRefIds: Array<string>,
): Array<T> {
  return tagRefIds.length === 0
    ? entries
    : entries.filter((entry) =>
        entry.tags.some((tag) => tagRefIds.includes(tag.ref_id)),
      );
}
