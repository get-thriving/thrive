import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ToolPanel } from "#/core/infra/component/layout/tool-panel";
import { renderWithProviders } from "#/core/testing/render";

describe("ToolPanel", () => {
  it("draws a tool as the first column, with a body that scrolls", async () => {
    renderWithProviders(
      <ToolPanel>
        <p>Pomodoro</p>
      </ToolPanel>,
      { path: "/app/workspace/tools/pomodoro" },
    );

    const body = (await screen.findByText("Pomodoro")).closest(
      "#tool-panel-content",
    );
    expect(body?.hasAttribute("data-strata-scroll")).toBe(true);
    expect(body?.closest("#tool-panel")).not.toBeNull();
  });
});
