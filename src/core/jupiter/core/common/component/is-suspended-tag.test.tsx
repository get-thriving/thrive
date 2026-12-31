import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { IsSuspendedTag } from "#/core/common/component/is-suspended-tag";
import { renderWithProviders } from "#/core/testing/render";

describe("IsSuspendedTag", () => {
  it("says a suspended entity is so", async () => {
    renderWithProviders(<IsSuspendedTag isSuspended />);

    expect(await screen.findByText("Suspended")).toBeTruthy();
  });

  it("says nothing of one that is not", async () => {
    renderWithProviders(
      <>
        <p>page</p>
        <IsSuspendedTag isSuspended={false} />
      </>,
    );

    await screen.findByText("page");
    expect(screen.queryByText("Suspended")).toBeNull();
  });
});
