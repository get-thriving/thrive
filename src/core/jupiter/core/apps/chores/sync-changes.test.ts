import type {
  Chore,
  ChoreName,
  RecurringTaskSkipRule,
  Timestamp,
} from "@jupiter/webapi-client";
import { Eisen, RecurringTaskPeriod } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  chorePutBackUpdateArgs,
  choreSyncChanges,
} from "#/core/apps/chores/sync-changes";
import { aChoreOf } from "#/core/apps/chores/testing/chore";

const SYNCED = aChoreOf("7", "Water the plants", RecurringTaskPeriod.WEEKLY);

/** The chore as edited since, its tasks as they were. */
function edited(changes: Partial<Chore>): Chore {
  return {
    ...SYNCED,
    ...changes,
    sync_pending_since: "2026-06-02T09:00:00Z" as Timestamp,
  };
}

describe("choreSyncChanges", () => {
  it("is nothing for a chore as its tasks have it", () => {
    expect(choreSyncChanges(SYNCED)).toEqual([]);
  });

  it("names each field the tasks copy that changed, from what to what", () => {
    const chore = edited({
      name: "Feed the cat" as ChoreName,
      gen_params: {
        ...SYNCED.gen_params,
        eisen: Eisen.URGENT,
        skip_rule: "odd" as RecurringTaskSkipRule,
      },
    });

    expect(choreSyncChanges(chore)).toEqual([
      { what: "Name", from: "Water the plants", to: "Feed the cat" },
      { what: "Eisenhower", from: "Regular", to: "Urgent" },
      { what: "Skip rule", from: "not set", to: "odd" },
    ]);
  });

  it("leaves out what the tasks don't copy", () => {
    const chore = edited({
      suspended: true,
      must_do: true,
      end_at_date: null,
      stack_ref_id: "s1",
    });

    expect(choreSyncChanges(chore)).toEqual([]);
  });
});

describe("chorePutBackUpdateArgs", () => {
  it("puts back what the tasks have, and changes nothing else", () => {
    const chore = edited({
      name: "Feed the cat" as ChoreName,
      is_key: true,
      gen_params: { ...SYNCED.gen_params, eisen: Eisen.URGENT },
    });

    expect(chorePutBackUpdateArgs(chore)).toMatchObject({
      ref_id: "7",
      name: { should_change: true, value: "Water the plants" },
      is_key: { should_change: true, value: false },
      eisen: { should_change: true, value: Eisen.REGULAR },
      actionable_from_day: { should_change: true, value: null },
      skip_rule: { should_change: true, value: null },
      aspect_ref_id: { should_change: false },
      must_do: { should_change: false },
      start_at_date: { should_change: false },
      suspended: { should_change: false },
      schedulability: { should_change: false },
    });
  });
});
