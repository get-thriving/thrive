import { InitiativeStatus } from "@jupiter/webapi-client";
import { expect, it } from "vitest";

import { sortInitiativesNaturally } from "#/core/apps/initiatives/root";
import {
  anInitiative,
  anInitiativeFound,
} from "#/core/apps/initiatives/testing/initiative";

it("has those in progress first, the finished last, and then goes by dates", () => {
  const entries = [
    anInitiative("1", "Done", { status: InitiativeStatus.FINISHED }),
    anInitiative("2", "To come", { status: InitiativeStatus.NOT_STARTED }),
    anInitiative("3", "Later", { start_date: "2026-Q2" }),
    anInitiative("4", "Longer", { end_date: "2027-Q1" }),
    anInitiative("5", "B"),
    anInitiative("6", "A"),
  ].map((initiative) => anInitiativeFound(initiative));
  const before = [...entries];

  expect(
    sortInitiativesNaturally(entries).map((it) => it.initiative.name),
  ).toEqual(["A", "B", "Longer", "Later", "To come", "Done"]);
  expect(entries).toEqual(before);
});
