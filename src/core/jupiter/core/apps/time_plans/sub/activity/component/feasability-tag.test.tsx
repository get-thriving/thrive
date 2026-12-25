import { TimePlanActivityFeasability } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { TimePlanActivityFeasabilityTag } from "#/core/apps/time_plans/sub/activity/component/feasability-tag";
import { renderWithProviders } from "#/core/testing/render";

describe("TimePlanActivityFeasabilityTag", () => {
  it.each([
    [TimePlanActivityFeasability.MUST_DO, "Must Do", "MuiChip-colorSuccess"],
    [
      TimePlanActivityFeasability.NICE_TO_HAVE,
      "Nice To Have",
      "MuiChip-colorWarning",
    ],
    [TimePlanActivityFeasability.STRETCH, "Stretch", "MuiChip-colorInfo"],
  ])("names %s in its colour", (feasability, name, colour) => {
    renderWithProviders(
      <TimePlanActivityFeasabilityTag feasability={feasability} />,
    );

    expect(
      screen
        .getByText(name)
        .closest(".MuiChip-root")!
        .classList.contains(colour),
    ).toBe(true);
  });
});
