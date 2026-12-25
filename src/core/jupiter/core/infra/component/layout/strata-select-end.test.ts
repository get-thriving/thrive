import { afterEach, describe, expect, it } from "vitest";

import { strataSelectEnd } from "#/core/infra/component/layout/strata-select-end";

function column(): HTMLElement {
  return document.querySelector<HTMLElement>("[data-strata-column]")!;
}

describe("strataSelectEnd", () => {
  afterEach(() => {
    document.body.innerHTML = "";
  });

  it("selects the first or last item of the list the keyboard is in", () => {
    document.body.innerHTML = `
      <section data-strata-column>
        <div data-strata-section tabindex="-1">
          <a data-strata-item tabindex="0" id="a"></a>
          <a data-strata-item tabindex="0" id="b"></a>
          <a data-strata-item tabindex="0" id="c"></a>
        </div>
        <div data-strata-section tabindex="-1" id="last"></div>
      </section>`;
    for (const item of document.querySelectorAll<HTMLElement>(
      "[data-strata-item]",
    )) {
      item.scrollIntoView = () => {};
    }
    document.getElementById("b")!.focus();

    expect(strataSelectEnd(column(), "bottom")).toBe(true);
    expect(document.activeElement?.id).toBe("c");
    expect(strataSelectEnd(column(), "top")).toBe(true);
    expect(document.activeElement?.id).toBe("a");
  });

  it("takes a column's own list, with the keyboard on the column", () => {
    document.body.innerHTML = `
      <section data-strata-column tabindex="-1">
        <a data-strata-item tabindex="0" id="a"></a>
        <a data-strata-item tabindex="0" id="b"></a>
      </section>`;
    for (const item of document.querySelectorAll<HTMLElement>(
      "[data-strata-item]",
    )) {
      item.scrollIntoView = () => {};
    }

    expect(strataSelectEnd(column(), "bottom")).toBe(true);
    expect(document.activeElement?.id).toBe("b");
  });

  it("with sections and nothing selected, focuses the last at the bottom only", () => {
    document.body.innerHTML = `
      <section data-strata-column>
        <div data-strata-section tabindex="-1" id="first"></div>
        <div data-strata-section tabindex="-1" id="last"></div>
      </section>`;

    expect(strataSelectEnd(column(), "top")).toBe(false);
    expect(strataSelectEnd(column(), "bottom")).toBe(true);
    expect(document.activeElement?.id).toBe("last");
  });
});
