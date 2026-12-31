import { describe, expect, it } from "vitest";

import { strataEntityLabel } from "#/core/infra/strata/strata-entity-label";
import type { StrataLabelInput } from "#/core/infra/strata/strata-label";

function called(noun: string) {
  const label = strataEntityLabel(noun);
  return (input: StrataLabelInput) =>
    typeof label === "function" ? label(input) : label;
}

const label = called("Habit");

describe("strataEntityLabel", () => {
  it("is the entity's name, found by the id the url ends with", () => {
    expect(
      label({
        loaderData: { habit: { ref_id: "3", name: "Walk" } },
        pathname: "/app/workspace/apps/habits/3",
        params: {},
      }),
    ).toBe("Walk");
  });

  it("is what it is and its id when the name is not there", () => {
    expect(
      label({
        loaderData: undefined,
        pathname: "/app/workspace/apps/habits/3",
        params: {},
      }),
    ).toBe("Habit 3");
    expect(called("")({ loaderData: {}, pathname: "/x/3", params: {} })).toBe(
      "3",
    );
  });
});
