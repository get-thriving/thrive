import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { AppComponentTag } from "#/core/infra/component/app-component-tag";
import { renderWithProviders } from "#/core/testing/render";

describe("AppComponentTag", () => {
  it("names the part of the app an event came from", async () => {
    renderWithProviders(<AppComponentTag source="WebUi@1.2.3" />);

    expect(await screen.findByText("Web Ui")).toBeTruthy();
  });
});
