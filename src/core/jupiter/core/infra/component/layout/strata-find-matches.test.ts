import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { strataFindMatches } from "#/core/infra/component/layout/strata-find-matches";

describe("strataFindMatches", () => {
  beforeEach(() => {
    // The ranges that are laid out on the page; this DOM lays out nothing.
    vi.spyOn(Range.prototype, "getClientRects").mockReturnValue([
      {},
    ] as unknown as DOMRectList);
  });

  afterEach(() => {
    vi.restoreAllMocks();
    document.body.innerHTML = "";
  });

  it("finds the query in the text of the open columns, in order", () => {
    document.body.innerHTML = `
      <nav>walk in the rail</nav>
      <section data-strata-column>
        <p>Walk the dog, then walk home</p>
        <p aria-hidden="true">walk hidden</p>
        <div data-strata-find>walk in the find bar</div>
        <p>Run</p>
      </section>`;

    const matches = strataFindMatches("walk");

    expect(matches.map((range) => range.toString())).toEqual(["Walk", "walk"]);
    expect(matches[1].startOffset).toBe(19);
  });

  it("finds nothing for an empty query", () => {
    document.body.innerHTML = "<section data-strata-column><p>a</p></section>";

    expect(strataFindMatches("  ")).toEqual([]);
  });
});
