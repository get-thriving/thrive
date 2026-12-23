import { describe, expect, it, vi } from "vitest";

import { strataOpenItem } from "#/core/infra/component/layout/strata-open-item";

function item(html: string, selectable = false) {
  const element = document.createElement("li");
  element.innerHTML = html;
  if (selectable) {
    element.setAttribute("data-strata-selectable", "");
  }
  const clicked: string[] = [];
  element.addEventListener("click", (event) => {
    event.preventDefault();
    clicked.push((event.target as HTMLElement).tagName);
  });
  return { element, clicked };
}

describe("strataOpenItem", () => {
  it("follows the item's first link", () => {
    const { element, clicked } = item('<a href="/a">A</a><a href="/b">B</a>');

    strataOpenItem(element);

    expect(clicked).toEqual(["A"]);
  });

  it("clicks the item itself without a link, or when it is picked", () => {
    const plain = item("<span>Card</span>");
    const picked = item('<a href="/a">A</a>', true);
    const linkClick = vi.fn();
    picked.element.querySelector("a")!.addEventListener("click", linkClick);

    strataOpenItem(plain.element);
    strataOpenItem(picked.element);

    expect(plain.clicked).toEqual(["LI"]);
    expect(picked.clicked).toEqual(["LI"]);
    expect(linkClick).not.toHaveBeenCalled();
  });
});
