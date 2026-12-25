import { describe, expect, it } from "vitest";

import { SAMPLE_SCREENS } from "~/components/sample-screens";
import { expectSoundScreen } from "~/testing/sample-screens";

describe("the sample screens", () => {
  it("are shown in tab order, each once", () => {
    expect(SAMPLE_SCREENS.map((screen) => screen.id)).toEqual([
      "timeplan",
      "projects",
      "calendar",
      "habits",
      "smartlists",
      "journal",
      "people",
      "life",
    ]);
  });

  it.each(SAMPLE_SCREENS.map((screen) => [screen.id, screen]))(
    "hold only what their views can draw: %s",
    (_id, screen) => {
      expectSoundScreen(screen);
    },
  );

  it("each have a tab label of their own", () => {
    const labels = SAMPLE_SCREENS.map((screen) => screen.label);

    expect(new Set(labels).size).toBe(labels.length);
  });
});
