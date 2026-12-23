import type { Vision, WidgetGeometry } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { DateTime } from "luxon";
import { describe, expect, it } from "vitest";

import { LifeVisionWidget } from "#/core/apps/life_plan/component/life-vision-widget";
import { aNote } from "#/core/common/sub/notes/testing/note";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

const BASE = {
  rightNow: DateTime.fromISO("2026-06-15T09:00:00Z"),
  timezone: "UTC" as never,
  topLevelInfo: makeTopLevelInfo(),
  geometry: {} as WidgetGeometry,
};

describe("LifeVisionWidget", () => {
  it("shows the start of the active vision, and goes to edit it", async () => {
    renderWithProviders(
      <LifeVisionWidget
        {...BASE}
        activeVision={{ vision: { ref_id: "4" } as Vision, note: aNote() }}
      />,
    );

    expect(await screen.findByText("Walk at dawn")).toBeTruthy();
    expect(
      screen.getByRole("link", { name: "Edit" }).getAttribute("href"),
    ).toBe("/app/workspace/apps/life-plan/visions/new-draft");
  });

  it("asks for a vision when there is none", async () => {
    renderWithProviders(<LifeVisionWidget {...BASE} />);

    expect(
      await screen.findByText("You need to create a vision first."),
    ).toBeTruthy();
  });
});
