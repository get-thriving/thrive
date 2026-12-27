import { within } from "@testing-library/react";
import { DateTime } from "luxon";
import { describe, expect, it } from "vitest";

import { SyncSection, sinceWhen } from "#/core/common/component/sync-section";
import type { SyncChange } from "#/core/common/sync-change";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

const RENAMED: SyncChange[] = [
  { what: "Name", from: "Water the plants", to: "Feed the cat" },
];

function show(
  pendingSince: string | null,
  changes: SyncChange[] = [],
  inputsEnabled = true,
) {
  return renderWithProviders(
    <SyncSection
      kind="chore"
      noun="chore"
      topLevelInfo={makeTopLevelInfo()}
      inputsEnabled={inputsEnabled}
      pendingSince={pendingSince}
      changes={changes}
    />,
  );
}

function section(): HTMLElement {
  return document.getElementById("chore-sync")!;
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

describe("SyncSection", () => {
  it("says an entity as its tasks have it is in sync, and can still sync", () => {
    show(null);

    expect(within(section()).getByText("in sync")).toBeTruthy();
    expect(
      within(section()).getByText(/Its tasks are made from the chore as it is/),
    ).toBeTruthy();
    expect(
      within(section()).getByRole("button", { name: "Sync now" }),
    ).toHaveAttribute("id", "chore-sync-now");
    expect(
      within(section()).queryByRole("button", { name: "Put back" }),
    ).toBeNull();
  });

  it("lists what a sync would change, and offers to put it back", () => {
    show(DateTime.now().minus({ minutes: 5 }).toISO(), RENAMED);

    expect(
      within(section()).getByText("waiting since 5 minutes ago"),
    ).toBeTruthy();
    expect(
      within(section()).getByText(/This chore's tasks don't have these/),
    ).toBeTruthy();
    expect(
      document.querySelector("[data-sync-change='Name']")!.textContent,
    ).toBe("Name: Water the plants → Feed the cat");
    expect(
      within(section()).getByRole("button", { name: "Sync now" }),
    ).toHaveAttribute("value", "gen");
    expect(
      within(section()).getByRole("button", { name: "Put back" }),
    ).toHaveAttribute("value", "put-back");
  });

  it("does nothing for someone who may only read it", () => {
    show(null, [], false);

    expect(
      within(section()).getByRole("button", { name: "Sync now" }),
    ).toBeDisabled();
  });
});
