import { describe, expect, it } from "vitest";

import { withStackMembers } from "#/core/apps/time_plans/store/mutations/stack-members";

const BEFORE = "2026-06-01T09:00:00Z";
const NOW = "2026-06-15T09:00:00Z";

const TABLE = {
  "1": { ref_id: "1", stack_ref_id: "s", last_modified_time: BEFORE },
  "2": { ref_id: "2", stack_ref_id: "s", last_modified_time: BEFORE },
  "3": { ref_id: "3", stack_ref_id: null, last_modified_time: BEFORE },
  "4": { ref_id: "4", stack_ref_id: "t", last_modified_time: BEFORE },
};

describe("withStackMembers", () => {
  it("moves the listed members in and the rest out, and leaves others be", () => {
    const updated = withStackMembers(TABLE, "s", ["2", "3", "4"], NOW);

    expect(updated).toEqual({
      "1": { ref_id: "1", stack_ref_id: null, last_modified_time: NOW },
      "2": TABLE["2"],
      "3": { ref_id: "3", stack_ref_id: "s", last_modified_time: NOW },
      "4": { ref_id: "4", stack_ref_id: "s", last_modified_time: NOW },
    });
    expect(updated["2"]).toBe(TABLE["2"]);
  });

  it("does not change the table it was given", () => {
    withStackMembers(TABLE, "s", [], NOW);

    expect(TABLE["1"].stack_ref_id).toBe("s");
  });
});
