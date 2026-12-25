import { describe, it } from "vitest";

import { SAMPLE_SCREEN_SMART_LISTS } from "~/components/sample-screen-smart-lists";
import { expectSoundScreen } from "~/testing/sample-screens";

describe("the sample smart lists screen", () => {
  it("holds only what its views can draw", () => {
    expectSoundScreen(SAMPLE_SCREEN_SMART_LISTS);
  });
});
