import { describe, expect, it } from "vitest";

import {
  STACK_ROWS,
  StackRowFormSchema,
  stackNameProblem,
  stackRowChanges,
  stackRowFields,
  stackRowValues,
} from "#/core/common/stack-inline-rows";

describe("stackRowValues", () => {
  it("shows each row's part of the stack and what is in it", () => {
    expect(
      stackRowValues(
        { name: "Saturday", aspect_ref_id: "1", chapter_ref_id: "3" },
        ["7", "8"],
      ),
    ).toEqual({
      name: "Saturday",
      members: ["7", "8"],
      lifePlan: { aspect: "1", chapter: "3", goal: null },
    });
  });
});

describe("stackRowFields", () => {
  it("posts each row's values as the form has them", () => {
    expect(stackRowFields.name("Saturday")).toEqual({ name: "Saturday" });
    expect(stackRowFields.members(["7", "8"])).toEqual({ members: "7,8" });
    expect(stackRowFields.members([])).toEqual({ members: "" });
    expect(
      stackRowFields.lifePlan({ aspect: "1", chapter: null, goal: "4" }),
    ).toEqual({ aspect: "1", chapter: "", goal: "4" });
  });
});

describe("stackNameProblem", () => {
  it("is an empty name", () => {
    expect(stackNameProblem("  ")).toBe("A stack needs a name");
    expect(stackNameProblem("Saturday")).toBeNull();
  });
});

describe("stackRowChanges", () => {
  const changed = (form: Record<string, string>) =>
    Object.fromEntries(
      Object.entries(stackRowChanges(StackRowFormSchema.parse(form))).filter(
        ([, action]) => action.should_change,
      ),
    );

  it("has a row for each part of a stack", () => {
    expect(STACK_ROWS).toEqual(["name", "members", "life-plan"]);
  });

  it.each([
    [
      { row: "name", name: "Sunday" },
      { name: { should_change: true, value: "Sunday" } },
    ],
    [
      { row: "members", members: " 7, ,8 " },
      { members: { should_change: true, value: ["7", "8"] } },
    ],
    [{ row: "members" }, { members: { should_change: true, value: [] } }],
    [
      { row: "life-plan", aspect: "2", chapter: "", goal: "9" },
      {
        aspect_ref_id: { should_change: true, value: "2" },
        chapter_ref_id: { should_change: true, value: null },
        goal_ref_id: { should_change: true, value: "9" },
      },
    ],
  ])("for %j changes %j", (form, expected) => {
    expect(changed(form)).toEqual(expected);
  });
});
