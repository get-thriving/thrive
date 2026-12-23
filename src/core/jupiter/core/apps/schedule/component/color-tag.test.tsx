import { ScheduleStreamColor } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { ScheduleStreamColorTag } from "#/core/apps/schedule/component/color-tag";
import { scheduleStreamColorHex } from "#/core/apps/schedule/sub/stream/color";
import { renderWithProviders } from "#/core/testing/render";

describe("ScheduleStreamColorTag", () => {
  it("is a dot of the stream's color", () => {
    const { container } = renderWithProviders(
      <ScheduleStreamColorTag color={ScheduleStreamColor.RED} />,
    );

    const dot = container.querySelector("div.MuiBox-root")!;
    expect(getComputedStyle(dot).backgroundColor).toBe(
      scheduleStreamColorHex(ScheduleStreamColor.RED),
    );
  });
});
