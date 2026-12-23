import { describe, it } from "vitest";

import { SAMPLE_SCREEN_CALENDAR } from "~/components/sample-screen-calendar";
import { expectSoundScreen } from "~/testing/sample-screens";

describe("the sample calendar screen", () => {
  it("holds only what its views can draw", () => {
    expectSoundScreen(SAMPLE_SCREEN_CALENDAR);
  });
});
