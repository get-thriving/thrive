import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { strataHintTargets } from "#/core/infra/component/layout/strata-hint-targets";

describe("strataHintTargets", () => {
  let covered: string | null = null;

  beforeEach(() => {
    covered = null;
    // Lay every element out in a box of its own, by its place in the page, and
    // answer what is at a point with the element whose box it is in.
    vi.spyOn(HTMLElement.prototype, "getBoundingClientRect").mockImplementation(
      function (this: HTMLElement) {
        const at = Array.from(document.querySelectorAll("*")).indexOf(this);
        const small = this.dataset.small !== undefined;
        const top = at * 20;
        return {
          left: 0,
          top,
          right: small ? 2 : 100,
          bottom: top + (small ? 2 : 10),
          width: 100,
          height: 10,
        } as DOMRect;
      },
    );
    vi.spyOn(HTMLElement.prototype, "getClientRects").mockReturnValue([
      {},
    ] as unknown as DOMRectList);
    document.elementFromPoint = (_x: number, y: number) => {
      const all = Array.from(document.querySelectorAll<HTMLElement>("*"));
      const hit = all[Math.floor(y / 20)] ?? null;
      return hit?.id === covered ? document.body : hit;
    };
  });

  afterEach(() => {
    vi.restoreAllMocks();
    document.body.innerHTML = "";
  });

  it("offers what can be pressed or typed in, in the columns, in page order", () => {
    document.body.innerHTML = `
      <nav><a href="/rail" id="rail">Rail</a></nav>
      <section data-strata-column tabindex="-1">
        <a href="/a" id="link">A</a>
        <button id="button">B</button>
        <button disabled id="disabled">C</button>
        <input type="hidden" id="hidden">
        <input data-small id="tiny">
        <button id="covered">D</button>
        <div data-strata-selectable id="card"><a href="/card" id="in-card">Card</a></div>
        <div data-rfd-drag-handle-draggable-id="1" role="button" id="handle"><a href="/x" id="in-handle">X</a></div>
        <div data-strata-hints><button id="hint">H</button></div>
      </section>`;
    covered = "covered";

    expect(strataHintTargets().map((it) => it.id)).toEqual([
      "link",
      "button",
      "card",
      "in-handle",
    ]);
  });
});
