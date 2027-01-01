import { expect, it } from "vitest";

import { initiativeToneColors } from "#/core/apps/initiatives/component/tone";
import type { InitiativeTone } from "#/core/apps/initiatives/standing";

it("tells every tone from the others by its chip", () => {
  const tones: InitiativeTone[] = ["good", "done", "warning", "bad", "neutral"];
  const chips = tones.map((tone) => initiativeToneColors(tone).chip);
  expect(new Set(chips).size).toBe(tones.length);
});
