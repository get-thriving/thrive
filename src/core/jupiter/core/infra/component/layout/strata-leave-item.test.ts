import { afterEach, describe, expect, it } from "vitest";

import { strataLeaveItem } from "#/core/infra/component/layout/strata-leave-item";

describe("strataLeaveItem", () => {
  afterEach(() => {
    document.body.innerHTML = "";
  });

  it("takes the focus from an item up to its section", () => {
    document.body.innerHTML = `
      <section data-strata-column data-focused="true" tabindex="-1">
        <div data-strata-section tabindex="-1" id="section">
          <a data-strata-item tabindex="0" id="item">Walk</a>
        </div>
      </section>`;
    document.getElementById("item")!.focus();

    expect(strataLeaveItem()).toBe(true);
    expect(document.activeElement?.id).toBe("section");
  });

  it("takes it to the column when there is no section to take it", () => {
    document.body.innerHTML = `
      <section data-strata-column tabindex="-1" id="column">
        <a data-strata-item tabindex="0" id="item">Walk</a>
      </section>`;
    document.getElementById("item")!.focus();

    expect(strataLeaveItem()).toBe(true);
    expect(document.activeElement?.id).toBe("column");
  });

  it("leaves an item of a column that is not focused, or no item", () => {
    document.body.innerHTML = `
      <section data-strata-column><a data-strata-item tabindex="0" id="item">Walk</a></section>
      <section data-strata-column data-focused="true"><a tabindex="0" id="link">Go</a></section>`;
    document.getElementById("item")!.focus();
    expect(strataLeaveItem()).toBe(false);
    expect(document.activeElement?.id).toBe("item");

    document.getElementById("link")!.focus();
    expect(strataLeaveItem()).toBe(false);
  });
});
