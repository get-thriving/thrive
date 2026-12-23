import { describe, expect, it } from "vitest";

import {
  strataColors,
  strataColorVariablesCss,
  strataMuiPalette,
  strataPalettes,
} from "#/core/infra/component/strata-tokens";

describe("the Strata tokens", () => {
  it("give both schemes the same colors by name", () => {
    expect(Object.keys(strataPalettes.light).sort()).toEqual(
      Object.keys(strataPalettes.dark).sort(),
    );
  });

  it("name each color by its CSS variable", () => {
    expect(strataColors.ground).toBe("var(--strata-ground)");
    expect(strataColors.textMuted).toBe("var(--strata-text-muted)");
  });

  it("set the variables of both schemes, dark by default", () => {
    const css = strataColorVariablesCss();

    expect(css).toContain(
      `:root,:root[data-color-scheme="dark"]{--strata-ground:${strataPalettes.dark.ground};`,
    );
    expect(css).toContain(
      `:root[data-color-scheme="light"]{--strata-ground:${strataPalettes.light.ground};`,
    );
    expect(css).toContain("color-scheme:light;");
  });

  it("map a scheme onto MUI's palette with its real colors", () => {
    const light = strataMuiPalette("light");

    expect(light.mode).toBe("light");
    expect(light.primary.main).toBe(strataPalettes.light.amber);
    expect(light.background.default).toBe(strataPalettes.light.ground);
    expect(strataMuiPalette("dark").action.hover).not.toBe(light.action.hover);
  });
});
