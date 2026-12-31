import type { Contact, SmartListItem, Tag } from "@jupiter/webapi-client";

import { passesFilter } from "#/core/infra/section-filters";

/** The tags and contacts of the items of a smart list, by item ref id. */
export interface SmartListItemLinks {
  genericTagsByItemRefId: Record<string, Tag[]>;
  contactsByItemRefId: Record<string, Contact[]>;
}

/**
 * The items that are done or not as picked, with one of the tags and one of
 * the contacts picked. Nothing picked for one of them lets every item through.
 */
export function smartListItemsWith(
  items: SmartListItem[],
  links: SmartListItemLinks,
  picked: { done: boolean[]; tags: string[]; contacts: string[] },
): SmartListItem[] {
  return items.filter(
    (item) =>
      (picked.done.length === 0 || picked.done.includes(item.is_done)) &&
      passesFilter(picked.tags, links.genericTagsByItemRefId[item.ref_id]) &&
      passesFilter(picked.contacts, links.contactsByItemRefId[item.ref_id]),
  );
}
