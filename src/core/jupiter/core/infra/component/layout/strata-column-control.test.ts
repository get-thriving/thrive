import { describe, expect, it } from "vitest";

import { strataColumnControl } from "#/core/infra/component/layout/strata-column-control";

describe("strataColumnControl", () => {
  it("finds the column's own control, not one of a column inside it", () => {
    const outer = document.createElement("section");
    outer.setAttribute("data-strata-column", "");
    outer.innerHTML = `
      <section data-strata-column><button data-strata-close id="inner"></button></section>
      <header><button data-strata-close id="own"></button></header>`;

    expect(strataColumnControl(outer, "[data-strata-close]")?.id).toBe("own");
    expect(strataColumnControl(outer, "[data-strata-menu]")).toBeNull();
  });
});
