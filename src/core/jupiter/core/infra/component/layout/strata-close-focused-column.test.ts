import { afterEach, describe, expect, it } from "vitest";

import { strataCloseFocusedColumn } from "#/core/infra/component/layout/strata-close-focused-column";

function clicks(id: string): string[] {
  const seen: string[] = [];
  document.getElementById(id)!.addEventListener("click", () => seen.push(id));
  return seen;
}

describe("strataCloseFocusedColumn", () => {
  afterEach(() => {
    document.body.innerHTML = "";
  });

  it("uses the control of the focused column", () => {
    document.body.innerHTML = `
      <section data-strata-column><button data-strata-close id="first"></button></section>
      <section data-strata-column data-focused="true"><button data-strata-close id="focused"></button></section>`;
    const first = clicks("first");
    const focused = clicks("focused");

    expect(strataCloseFocusedColumn()).toBe(true);
    expect(focused).toEqual(["focused"]);
    expect(first).toEqual([]);
  });

  it("uses the only column's when none is focused", () => {
    document.body.innerHTML = `<section data-strata-column><button data-strata-close id="only"></button></section>`;
    const only = clicks("only");

    expect(strataCloseFocusedColumn()).toBe(true);
    expect(only).toEqual(["only"]);
  });

  it("does nothing without a column, or a control for it", () => {
    expect(strataCloseFocusedColumn()).toBe(false);
    document.body.innerHTML = "<section data-strata-column></section>";
    expect(strataCloseFocusedColumn()).toBe(false);
  });
});
