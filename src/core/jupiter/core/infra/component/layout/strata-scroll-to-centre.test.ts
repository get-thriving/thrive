import { afterEach, describe, expect, it } from "vitest";

import { strataScrollToCentre } from "#/core/infra/component/layout/strata-scroll-to-centre";

function box(top: number, height: number): DOMRect {
  return { top, bottom: top + height, height } as DOMRect;
}

function setUp(itemTop: number) {
  document.body.innerHTML = `
    <section data-strata-column id="column" style="overflow-y: auto">
      <div id="holder" style="overflow-y: auto"><p id="item"></p></div>
    </section>`;
  const holder = document.getElementById("holder")!;
  const column = document.getElementById("column")!;
  const item = document.getElementById("item")!;
  for (const scroller of [holder, column]) {
    Object.defineProperty(scroller, "scrollHeight", { value: 2000 });
    Object.defineProperty(scroller, "clientHeight", { value: 400 });
    scroller.getBoundingClientRect = () => box(100, 400);
  }
  item.getBoundingClientRect = () => box(itemTop, 40);
  return { holder, column, item };
}

describe("strataScrollToCentre", () => {
  afterEach(() => {
    document.body.innerHTML = "";
  });

  it("centres an element out of view, scrolling only inside its column", () => {
    const { holder, column, item } = setUp(900);

    strataScrollToCentre(item);

    // 900 - 100 - (400 - 40) / 2
    expect(holder.scrollTop).toBe(620);
    expect(column.scrollTop).toBe(0);
  });

  it("leaves an element in view where it is", () => {
    const { holder, item } = setUp(200);

    strataScrollToCentre(item);

    expect(holder.scrollTop).toBe(0);
  });
});
