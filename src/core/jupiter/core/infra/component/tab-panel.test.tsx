import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { TabPanel } from "#/core/infra/component/tab-panel";
import { renderWithProviders } from "#/core/testing/render";

describe("TabPanel", () => {
  it("shows only the tab picked", async () => {
    renderWithProviders(
      <>
        <TabPanel index={0} value={1}>
          <p>First</p>
        </TabPanel>
        <TabPanel index={1} value={1}>
          <p>Second</p>
        </TabPanel>
      </>,
    );

    expect(await screen.findByText("Second")).toBeTruthy();
    expect(screen.queryByText("First")).toBeNull();
    expect(
      (document.getElementById("simple-tabpanel-0") as HTMLElement).hidden,
    ).toBe(true);
  });
});
