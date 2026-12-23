import { TimePlanActivityKind } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { TimePlanActivityKindTag } from "#/core/apps/time_plans/sub/activity/component/kind-tag";
import { renderWithProviders } from "#/core/testing/render";

describe("TimePlanActivityKindTag", () => {
  it.each([
    [TimePlanActivityKind.FINISH, "Finish", "🏁", "MuiChip-colorSuccess"],
    [
      TimePlanActivityKind.MAKE_PROGRESS,
      "Make Progress",
      "📈",
      "MuiChip-colorInfo",
    ],
  ])("names %s, or shows its icon", (kind, name, icon, colour) => {
    renderWithProviders(
      <>
        <TimePlanActivityKindTag kind={kind} />
        <TimePlanActivityKindTag kind={kind} format="icon" />
      </>,
    );

    expect(
      screen
        .getByText(name)
        .closest(".MuiChip-root")!
        .classList.contains(colour),
    ).toBe(true);
    expect(screen.getByTitle(name).textContent).toBe(icon);
  });
});
