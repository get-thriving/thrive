import { afterEach, describe, expect, it } from "vitest";

import {
  strataFocusedItem,
  strataSectionItems,
} from "#/core/infra/component/layout/strata-section-items";

describe("the items of a section", () => {
  afterEach(() => {
    document.body.innerHTML = "";
  });

  it("are its own, in order, not those of a section inside it", () => {
    document.body.innerHTML = `
      <div data-strata-section id="scope">
        <a data-strata-item id="a"></a>
        <div data-strata-section><a data-strata-item id="nested"></a></div>
        <a data-strata-item id="b"></a>
      </div>`;

    expect(
      strataSectionItems(document.getElementById("scope")!).map((it) => it.id),
    ).toEqual(["a", "b"]);
  });

  it("know the one the focus is on itself", () => {
    document.body.innerHTML = `
      <div data-strata-section>
        <div data-strata-item tabindex="0" id="item"><a href="/x" id="link">x</a></div>
      </div>`;

    document.getElementById("item")!.focus();
    expect(strataFocusedItem()?.id).toBe("item");

    document.getElementById("link")!.focus();
    expect(strataFocusedItem()).toBeNull();
  });
});
