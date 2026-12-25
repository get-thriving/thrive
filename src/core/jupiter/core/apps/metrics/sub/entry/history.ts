import type {
  Contact,
  EntityId,
  MetricEntry,
  Tag,
} from "@jupiter/webapi-client";
import { MetricDirection } from "@jupiter/webapi-client";

import { compareADate } from "#/core/common/adate";

/** The entries of a metric, the latest collected first. */
export function newestFirst(entries: MetricEntry[]): MetricEntry[] {
  return [...entries].sort(
    (e1, e2) => -compareADate(e1.collection_time, e2.collection_time),
  );
}

/** How an entry's value moved from the entry before it. */
export interface MetricEntryChange {
  arrow: "⬆" | "⬇";
  // The change to two places, with its sign: "+1.50" or "-0.25".
  diff: string;
  // Whether it moved the way the metric wants.
  good: boolean;
}

/**
 * How each entry moved from the one collected before it, by its ref id, for
 * entries given newest first. A metric with no direction, the first entry
 * and an entry that did not move have none.
 */
export function metricEntryChanges(
  entries: MetricEntry[],
  direction: MetricDirection,
): Map<EntityId, MetricEntryChange> {
  const changes = new Map<EntityId, MetricEntryChange>();
  if (direction === MetricDirection.NONE) {
    return changes;
  }

  for (let i = 0; i < entries.length - 1; i++) {
    const delta =
      Math.round((entries[i].value - entries[i + 1].value) * 100) / 100;
    if (delta === 0) {
      continue;
    }
    const isUp = delta > 0;
    changes.set(entries[i].ref_id, {
      arrow: isUp ? "⬆" : "⬇",
      diff: `${isUp ? "+" : ""}${delta.toFixed(2)}`,
      good: isUp === (direction === MetricDirection.UP_IS_GOOD),
    });
  }
  return changes;
}

/** Where an entry's tags and contacts are looked up. */
export interface MetricEntryLinks {
  tagsOf: (entry: MetricEntry) => Tag[];
  contactsOf: (entry: MetricEntry) => Contact[];
}

/**
 * The entries with one of the tags and one of the contacts picked. No tags
 * picked lets every entry through, and the same for contacts.
 */
export function metricEntriesWith(
  entries: MetricEntry[],
  links: MetricEntryLinks,
  picked: { tags: string[]; contacts: string[] },
): MetricEntry[] {
  const has = (refIds: string[], items: Array<{ ref_id: EntityId }>) =>
    refIds.length === 0 || items.some((item) => refIds.includes(item.ref_id));
  return entries.filter(
    (entry) =>
      has(picked.tags, links.tagsOf(entry)) &&
      has(picked.contacts, links.contactsOf(entry)),
  );
}
