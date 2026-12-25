import type { HabitName, Timestamp } from "@jupiter/webapi-client";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";
import { within } from "@testing-library/react";
import { DateTime } from "luxon";
import { describe, expect, it } from "vitest";

import {
  HabitSyncSection,
  sinceWhen,
} from "#/core/apps/habits/component/sync-section";
import { aHabitOf } from "#/core/apps/habits/testing/habit";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

const HABIT = aHabitOf("7", "Read a book", RecurringTaskPeriod.WEEKLY);

function show(habit = HABIT, inputsEnabled = true) {
  return renderWithProviders(
    <HabitSyncSection
      topLevelInfo={makeTopLevelInfo()}
      inputsEnabled={inputsEnabled}
      habit={habit}
    />,
  );
}

function section(): HTMLElement {
  return document.getElementById("habit-sync")!;
}

describe("sinceWhen", () => {
  it("says how long ago it was", () => {
    expect(sinceWhen(DateTime.now().minus({ hours: 2 }).toISO()!)).toBe(
      "2 hours ago",
    );
  });

  it("says the time itself when it is not one", () => {
    expect(sinceWhen("not a time")).toBe("not a time");
  });
});

describe("HabitSyncSection", () => {
  it("says a habit as its tasks have it is in sync, and can still sync", () => {
    show();

    expect(within(section()).getByText("in sync")).toBeTruthy();
    expect(
      within(section()).getByText(/Its tasks are made from the habit as it is/),
    ).toBeTruthy();
    expect(
      within(section()).getByRole("button", { name: "Sync now" }),
    ).toBeTruthy();
    expect(
      within(section()).queryByRole("button", { name: "Put back" }),
    ).toBeNull();
  });

  it("lists what a sync would change, and offers to put it back", () => {
    show({
      ...HABIT,
      name: "Read two books" as HabitName,
      sync_pending_since: DateTime.now()
        .minus({ minutes: 5 })
        .toISO() as Timestamp,
    });

    expect(
      within(section()).getByText("waiting since 5 minutes ago"),
    ).toBeTruthy();
    expect(
      document.querySelector("[data-sync-change='Name']")!.textContent,
    ).toBe("Name: Read a book → Read two books");
    expect(
      within(section()).getByRole("button", { name: "Sync now" }),
    ).toHaveAttribute("value", "gen");
    expect(
      within(section()).getByRole("button", { name: "Put back" }),
    ).toHaveAttribute("value", "put-back");
  });

  it("does nothing for someone who may only read it", () => {
    show(HABIT, false);

    expect(
      within(section()).getByRole("button", { name: "Sync now" }),
    ).toBeDisabled();
  });
});
