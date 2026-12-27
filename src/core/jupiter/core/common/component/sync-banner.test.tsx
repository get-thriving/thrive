import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { SyncBanner } from "#/core/common/component/sync-banner";
import { renderWithProviders } from "#/core/testing/render";

const TO = (refId: string) => `/app/workspace/apps/chores/chores/${refId}`;

describe("SyncBanner", () => {
  it("says the task may be behind its entity, and leads to it", () => {
    renderWithProviders(
      <SyncBanner
        kind="chore"
        noun="chore"
        to={TO}
        entity={{
          ref_id: "7",
          name: "Water the plants",
          sync_pending_since: "2026-06-02T09:00:00Z",
        }}
      />,
    );

    expect(
      screen.getByText(/Its chore, Water the plants, was edited/),
    ).toBeTruthy();
    expect(
      screen.getByRole("link", { name: "Go to chore" }).getAttribute("href"),
    ).toBe("/app/workspace/apps/chores/chores/7");
  });

  it("says nothing of an entity in sync, or of a task with none", () => {
    const inSync = { ref_id: "7", name: "Water the plants" };
    renderWithProviders(
      <>
        <SyncBanner kind="chore" noun="chore" to={TO} entity={inSync} />
        <SyncBanner kind="chore" noun="chore" to={TO} entity={null} />
        <SyncBanner kind="chore" noun="chore" to={TO} />
      </>,
    );

    expect(document.getElementById("chore-sync-banner")).toBeNull();
  });
});
