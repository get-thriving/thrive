import { TimePlanSource } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { TimePlanSourceTag } from "#/core/apps/time_plans/component/source-tag";
import { renderWithProviders } from "#/core/testing/render";

describe("TimePlanSourceTag", () => {
  it.each([
    [TimePlanSource.USER, "User", "MuiChip-colorInfo"],
    [TimePlanSource.GENERATED, "Recurring", "MuiChip-colorWarning"],
  ])("names a %s plan", (source, name, colour) => {
    renderWithProviders(<TimePlanSourceTag source={source} />);

    expect(
      screen
        .getByText(name)
        .closest(".MuiChip-root")!
        .classList.contains(colour),
    ).toBe(true);
  });
});
