import type { InitiativeTone } from "#/core/apps/initiatives/standing";
import { strataColors } from "#/core/infra/component/strata-tokens";

export interface ToneColors {
  /** The bar of something this way. */
  bar: string;
  /** The chip that says so, and its text. */
  chip: string;
  chipText: string;
}

export function initiativeToneColors(tone: InitiativeTone): ToneColors {
  switch (tone) {
    case "good":
      return {
        bar: strataColors.teal,
        chip: strataColors.tealTint,
        chipText: strataColors.tealText,
      };
    case "done":
      return {
        bar: strataColors.teal,
        chip: strataColors.teal,
        chipText: strataColors.ground,
      };
    case "warning":
      return {
        bar: strataColors.amber,
        chip: strataColors.amberTintStrong,
        chipText: strataColors.amber,
      };
    case "bad":
      return {
        bar: strataColors.coral,
        chip: `color-mix(in srgb, ${strataColors.coral} 15%, transparent)`,
        chipText: strataColors.coral,
      };
    case "neutral":
      return {
        bar: strataColors.disabled,
        chip: strataColors.raised,
        chipText: strataColors.textMuted,
      };
  }
}
