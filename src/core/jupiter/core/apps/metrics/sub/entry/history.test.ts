import type { Contact, Tag } from "@jupiter/webapi-client";
import { MetricDirection } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  metricEntriesWith,
  metricEntryChanges,
  newestFirst,
} from "#/core/apps/metrics/sub/entry/history";
import { aMetricEntry } from "#/core/apps/metrics/testing/metric-entry";

const OLD = aMetricEntry("1", { collection_time: "2026-06-01", value: 70 });
const MID = aMetricEntry("2", { collection_time: "2026-06-08", value: 71.5 });
const NEW = aMetricEntry("3", { collection_time: "2026-06-15", value: 71.5 });

describe("newestFirst", () => {
  it("puts the latest collected first, leaving the list as it was", () => {
    const entries = [MID, OLD, NEW];

    expect(newestFirst(entries)).toEqual([NEW, MID, OLD]);
    expect(entries).toEqual([MID, OLD, NEW]);
  });
});

describe("metricEntryChanges", () => {
  it("says how each entry moved from the one before it", () => {
    const changes = metricEntryChanges(
      [NEW, MID, OLD],
      MetricDirection.UP_IS_GOOD,
    );

    expect(changes.get(MID.ref_id)).toEqual({
      arrow: "⬆",
      diff: "+1.50",
      good: true,
    });
    expect(changes.has(NEW.ref_id)).toBe(false);
    expect(changes.has(OLD.ref_id)).toBe(false);
  });

  it("calls a fall good when down is good", () => {
    const changes = metricEntryChanges(
      [OLD, MID],
      MetricDirection.DOWN_IS_GOOD,
    );

    expect(changes.get(OLD.ref_id)).toEqual({
      arrow: "⬇",
      diff: "-1.50",
      good: true,
    });
    expect(
      metricEntryChanges([OLD, MID], MetricDirection.UP_IS_GOOD).get(OLD.ref_id)
        ?.good,
    ).toBe(false);
  });

  it("says nothing for a metric with no direction", () => {
    expect(metricEntryChanges([NEW, MID, OLD], MetricDirection.NONE).size).toBe(
      0,
    );
  });
});

describe("metricEntriesWith", () => {
  const home = { ref_id: "t1" } as Tag;
  const ana = { ref_id: "c1" } as Contact;
  const links = {
    tagsOf: (entry: { ref_id: string }) => (entry.ref_id === "1" ? [home] : []),
    contactsOf: (entry: { ref_id: string }) =>
      entry.ref_id === "2" ? [ana] : [],
  };

  it("lets every entry through when nothing is picked", () => {
    expect(
      metricEntriesWith([OLD, MID], links, { tags: [], contacts: [] }),
    ).toEqual([OLD, MID]);
  });

  it("keeps the entries with a tag and a contact picked", () => {
    expect(
      metricEntriesWith([OLD, MID], links, { tags: ["t1"], contacts: [] }),
    ).toEqual([OLD]);
    expect(
      metricEntriesWith([OLD, MID], links, { tags: [], contacts: ["c1"] }),
    ).toEqual([MID]);
    expect(
      metricEntriesWith([OLD, MID], links, {
        tags: ["t1"],
        contacts: ["c1"],
      }),
    ).toEqual([]);
  });
});
