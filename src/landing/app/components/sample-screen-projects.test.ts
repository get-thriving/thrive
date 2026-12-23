import { describe, it } from "vitest";

import { SAMPLE_SCREEN_PROJECTS } from "~/components/sample-screen-projects";
import { expectSoundScreen } from "~/testing/sample-screens";

describe("the sample projects screen", () => {
  it("holds only what its views can draw", () => {
    expectSoundScreen(SAMPLE_SCREEN_PROJECTS);
  });
});
