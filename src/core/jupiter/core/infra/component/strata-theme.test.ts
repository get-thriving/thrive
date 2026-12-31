import { describe, expect, it } from "vitest";

import {
  buildStrataTheme,
  STRATA_APP_BACKGROUND,
} from "#/core/infra/component/strata-theme";
import {
  strataColors,
  strataPalettes,
} from "#/core/infra/component/strata-tokens";

describe("buildStrataTheme", () => {
  it("is dark by default, in Strata's colors", () => {
    const theme = buildStrataTheme();

    expect(theme.palette.mode).toBe("dark");
    expect(theme.palette.primary.main).toBe(strataPalettes.dark.amber);
    expect(theme.palette.info.dark).toBe(strataPalettes.dark.text);
    expect(theme.palette.grey[50]).toBe(strataPalettes.dark.text);
  });

  it("draws the light scheme with its own colors", () => {
    const theme = buildStrataTheme("light");

    expect(theme.palette.mode).toBe("light");
    expect(theme.palette.background.default).toBe(strataPalettes.light.ground);
  });

  it("uses the ground for the app's background", () => {
    expect(STRATA_APP_BACKGROUND).toBe(strataColors.ground);
  });
});
