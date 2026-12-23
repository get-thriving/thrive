import { describe, expect, it } from "vitest";

import {
  strataSectionCollapsible,
  strataSectionSplittable,
} from "#/core/infra/component/layout/strata-section-actions";

function section(data: Record<string, string>): HTMLElement {
  const element = document.createElement("div");
  Object.assign(element.dataset, data);
  return element;
}

describe("what can be done with a section", () => {
  it("collapses any section but the fixed first, unless the column lends it its header", () => {
    expect(strataSectionCollapsible(section({}))).toBe(true);
    expect(strataSectionCollapsible(section({ strataSectionFixed: "" }))).toBe(
      false,
    );
    expect(
      strataSectionCollapsible(
        section({ strataSectionFixed: "", strataSectionLent: "" }),
      ),
    ).toBe(true);
  });

  it("splits a section with room for it", () => {
    expect(strataSectionSplittable(section({ strataSplittable: "true" }))).toBe(
      true,
    );
    expect(
      strataSectionSplittable(section({ strataSplittable: "false" })),
    ).toBe(false);
  });

  it("does neither to a section split out into a column", () => {
    const split = section({ strataSectionSplit: "", strataSplittable: "true" });

    expect(strataSectionCollapsible(split)).toBe(false);
    expect(strataSectionSplittable(split)).toBe(false);
  });
});
