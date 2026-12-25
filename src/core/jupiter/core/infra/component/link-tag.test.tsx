import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { LinkTag } from "#/core/infra/component/link-tag";
import { renderWithProviders } from "#/core/testing/render";

describe("LinkTag", () => {
  it("shows its label as a chip", async () => {
    renderWithProviders(<LinkTag label="Big Plan" color="info" />);

    expect(await screen.findByText("Big Plan")).toBeTruthy();
  });
});
