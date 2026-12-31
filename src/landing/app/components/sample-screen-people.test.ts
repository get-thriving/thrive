import { describe, it } from "vitest";

import { SAMPLE_SCREEN_PEOPLE } from "~/components/sample-screen-people";
import { expectSoundScreen } from "~/testing/sample-screens";

describe("the sample people screen", () => {
  it("holds only what its views can draw", () => {
    expectSoundScreen(SAMPLE_SCREEN_PEOPLE);
  });
});
