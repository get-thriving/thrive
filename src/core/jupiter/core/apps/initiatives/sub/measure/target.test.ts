import { describe, expect, it } from "vitest";

import { InitiativeTargetField } from "#/core/apps/initiatives/sub/measure/target";
import {
  aCheckEntry,
  aGymEntry,
  aMealsEntry,
  aPlaysEntry,
  aWeightEntry,
} from "#/core/apps/initiatives/testing/initiative";

describe("InitiativeTargetField", () => {
  it.each([
    aWeightEntry(),
    aPlaysEntry(),
    aCheckEntry(),
    aGymEntry(),
    aMealsEntry(),
  ])("takes every kind of target", ({ measure: { target } }) => {
    expect(InitiativeTargetField.parse(JSON.stringify(target))).toEqual(target);
  });

  it.each(["", "{", "null", '{"kind": "wish"}', '{"kind": "share"}'])(
    "refuses %o",
    (text) => {
      const result = InitiativeTargetField.safeParse(text);
      expect(result.success).toBe(false);
      expect(result.error?.issues[0].message).toBe("Not a target");
    },
  );
});
