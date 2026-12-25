import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { StandardDivider } from "#/core/infra/component/standard-divider";
import { renderWithProviders } from "#/core/testing/render";

describe("StandardDivider", () => {
  it("titles a group with a plain line and a section with a label", async () => {
    renderWithProviders(
      <>
        <StandardDivider title="Group" size="medium" />
        <StandardDivider title="Section" size="large" />
      </>,
    );

    expect(await screen.findByText("Group")).toBeTruthy();
    expect(screen.getByText("Section")).toBeTruthy();
  });
});
