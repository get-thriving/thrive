import { NamedEntityTag } from "@jupiter/webapi-client";
import { expect, it } from "vitest";

import {
  initiativePlaceOf,
  madeInitiativeLocation,
  newInitiativeForLocation,
  newInitiativeInLocation,
} from "#/core/apps/initiatives/new-initiative";

const NEW = "/app/workspace/apps/initiatives/new";
const at = (path: string) => new URL(path, "https://thrive.example");

it.each([
  [{ aspectRefId: "1" }, `${NEW}?aspect=1`],
  [{ aspectRefId: "1", chapterRefId: "2" }, `${NEW}?aspect=1&chapter=2`],
  [{ aspectRefId: "1", goalRefId: "3" }, `${NEW}?aspect=1&goal=3`],
])("goes in %o, and the page knows it", (place, path) => {
  expect(newInitiativeInLocation(place)).toBe(path);
  expect(initiativePlaceOf(at(path))).toEqual(place);
});

it("goes in no place of its own unless asked", () => {
  expect(initiativePlaceOf(at(NEW))).toBeNull();
});

it("leads to the target of what it was made for, or else to itself", () => {
  const path = newInitiativeForLocation({
    tag: NamedEntityTag.HABIT,
    refId: "4",
  });
  expect(path).toBe(`${NEW}?subject=Habit%3Astd%3A4`);
  expect(madeInitiativeLocation(at(path), "7")).toBe(
    "/app/workspace/apps/initiatives/7/measures/new?subject=Habit%3Astd%3A4",
  );
  expect(madeInitiativeLocation(at(NEW), "7")).toBe(
    "/app/workspace/apps/initiatives/7",
  );
  expect(madeInitiativeLocation(at(`${NEW}?subject=../..`), "7")).toBe(
    "/app/workspace/apps/initiatives/7",
  );
});
