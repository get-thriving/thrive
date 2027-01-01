import { InitiativeMeasureRole, NamedEntityTag } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  addToInitiativeLocation,
  madeForInitiativeLocation,
  newMeasureLocation,
  newSubjectLocation,
} from "#/core/apps/initiatives/sub/measure/for-initiative";

const NEW = "/app/workspace/apps/initiatives/3/measures/new";

it("says where to add something", () => {
  expect(newMeasureLocation("3", null)).toBe(NEW);
  expect(
    newMeasureLocation("3", InitiativeMeasureRole.EFFORT, {
      tag: NamedEntityTag.HABIT,
      refId: "4",
    }),
  ).toBe(`${NEW}?role=effort&subject=Habit%3Astd%3A4`);
});

it("says where to pick an initiative for something", () => {
  expect(
    addToInitiativeLocation({ tag: NamedEntityTag.HABIT, refId: "4" }),
  ).toBe("/app/workspace/apps/initiatives/add?subject=Habit%3Astd%3A4");
});

describe("something new for an initiative", () => {
  const made = (path: string) =>
    madeForInitiativeLocation(
      new URL(path, "https://thrive.example"),
      NamedEntityTag.METRIC,
      "7",
    );

  it("is made on its own page, which comes back to set its target", () => {
    const role = InitiativeMeasureRole.OUTCOME;
    const path = newSubjectLocation(NamedEntityTag.METRIC, "3", role);
    expect(path).toMatch("/app/workspace/apps/metrics/new?");
    expect(made(path)).toBe(`${NEW}?role=outcome&subject=Metric%3Astd%3A7`);
  });

  it("can have no role yet", () => {
    const path = newSubjectLocation(NamedEntityTag.METRIC, "3", null);
    expect(made(path)).toBe(`${NEW}?subject=Metric%3Astd%3A7`);
    expect(made(`${path}&initiativeRole=boss`)).toBe(
      `${NEW}?subject=Metric%3Astd%3A7`,
    );
  });

  it.each([
    "",
    "?forInitiative=",
    "?forInitiative=../../..",
    "?forInitiative=3x",
  ])("goes nowhere else for %o", (query) => {
    expect(made(`/app/workspace/apps/metrics/new${query}`)).toBeNull();
  });
});
