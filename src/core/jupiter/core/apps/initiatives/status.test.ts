import { InitiativeStatus } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  initiativeStatusName,
  initiativeStatusOffer,
  initiativeStatusOrder,
  initiativeStatusesSummary,
} from "#/core/apps/initiatives/status";

const YEAR = { start_date: "2026-01", end_date: "2026-12" };

it("names every status, and orders what is going on first", () => {
  expect(
    Object.values(InitiativeStatus)
      .sort((a, b) => initiativeStatusOrder(a) - initiativeStatusOrder(b))
      .map(initiativeStatusName),
  ).toEqual(["In progress", "Not started", "Finished"]);
});

it("counts the statuses there are", () => {
  expect(initiativeStatusesSummary([])).toBe("none");
  expect(
    initiativeStatusesSummary([
      InitiativeStatus.FINISHED,
      InitiativeStatus.IN_PROGRESS,
      InitiativeStatus.FINISHED,
    ]),
  ).toBe("1 in progress, 2 finished");
});

describe("initiativeStatusOffer", () => {
  it.each([
    // Before it starts, and on the day before.
    [InitiativeStatus.NOT_STARTED, "2025-12-31", null],
    [InitiativeStatus.NOT_STARTED, "2026-01-01", InitiativeStatus.IN_PROGRESS],
    [InitiativeStatus.IN_PROGRESS, "2026-06-15", null],
    // The last day is still a day of it.
    [InitiativeStatus.IN_PROGRESS, "2026-12-31", null],
    [InitiativeStatus.IN_PROGRESS, "2027-01-01", InitiativeStatus.FINISHED],
    [InitiativeStatus.NOT_STARTED, "2027-01-01", InitiativeStatus.FINISHED],
    [InitiativeStatus.FINISHED, "2026-06-15", null],
    [InitiativeStatus.FINISHED, "2027-01-01", null],
  ])("of one %s on %s is %s", (status, today, to) => {
    expect(initiativeStatusOffer(YEAR, status, today)?.to ?? null).toBe(to);
  });

  it("says why", () => {
    expect(
      initiativeStatusOffer(YEAR, InitiativeStatus.NOT_STARTED, "2026-02-01"),
    ).toMatchObject({
      why: "Its start, 1 Jan 2026, has come and it is not started.",
      text: "Start it",
    });
    expect(
      initiativeStatusOffer(YEAR, InitiativeStatus.IN_PROGRESS, "2027-02-01"),
    ).toMatchObject({
      why: "It ended on 31 Dec 2026 and is not finished.",
      text: "Mark finished",
    });
  });
});
