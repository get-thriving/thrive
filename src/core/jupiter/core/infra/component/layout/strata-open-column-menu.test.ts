import { afterEach, describe, expect, it } from "vitest";

import { strataOpenColumnMenu } from "#/core/infra/component/layout/strata-open-column-menu";

function clicks(id: string): string[] {
  const seen: string[] = [];
  document.getElementById(id)!.addEventListener("click", () => seen.push(id));
  return seen;
}

describe("strataOpenColumnMenu", () => {
  afterEach(() => {
    document.body.innerHTML = "";
  });

  it("uses the control of the focused column", () => {
    document.body.innerHTML = `
      <section data-strata-column><button data-strata-menu id="first"></button></section>
      <section data-strata-column data-focused="true"><button data-strata-menu id="focused"></button></section>`;
    const first = clicks("first");
    const focused = clicks("focused");

    expect(strataOpenColumnMenu()).toBe(true);
    expect(focused).toEqual(["focused"]);
    expect(first).toEqual([]);
  });

  it("uses the only column's when none is focused", () => {
    document.body.innerHTML = `<section data-strata-column><button data-strata-menu id="only"></button></section>`;
    const only = clicks("only");

    expect(strataOpenColumnMenu()).toBe(true);
    expect(only).toEqual(["only"]);
  });

  it("does nothing without a column, or a control for it", () => {
    expect(strataOpenColumnMenu()).toBe(false);
    document.body.innerHTML = "<section data-strata-column></section>";
    expect(strataOpenColumnMenu()).toBe(false);
  });
});
