import { describe, it } from "vitest";

import { SAMPLE_SCREEN_JOURNAL } from "~/components/sample-screen-journal";
import { expectSoundScreen } from "~/testing/sample-screens";

describe("the sample journal screen", () => {
  it("holds only what its views can draw", () => {
    expectSoundScreen(SAMPLE_SCREEN_JOURNAL);
  });
});
