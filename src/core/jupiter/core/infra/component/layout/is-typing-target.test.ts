import { afterEach, describe, expect, it } from "vitest";

import { isTypingTarget } from "#/core/infra/component/layout/is-typing-target";

function inPage(html: string, selector: string): Element {
  document.body.innerHTML = html;
  return document.querySelector(selector)!;
}

describe("isTypingTarget", () => {
  afterEach(() => {
    document.body.innerHTML = "";
  });

  it("is a field, something editable, or a layer over the columns", () => {
    expect(isTypingTarget(inPage("<input id=t>", "#t"))).toBe(true);
    expect(
      isTypingTarget(inPage("<label><textarea id=t></textarea></label>", "#t")),
    ).toBe(true);
    expect(
      isTypingTarget(
        inPage('<div contenteditable="true"><b id=t>x</b></div>', "#t"),
      ),
    ).toBe(true);
    expect(
      isTypingTarget(
        inPage('<div role="dialog"><button id=t></button></div>', "#t"),
      ),
    ).toBe(true);
    expect(
      isTypingTarget(inPage('<ul role="menu"><li id=t></li></ul>', "#t")),
    ).toBe(true);
    expect(
      isTypingTarget(
        inPage("<div data-strata-key-capture><span id=t></span></div>", "#t"),
      ),
    ).toBe(true);
  });

  it("is not the page itself, nor what is not an element", () => {
    expect(isTypingTarget(inPage("<button id=t></button>", "#t"))).toBe(false);
    expect(isTypingTarget(null)).toBe(false);
    expect(isTypingTarget(window)).toBe(false);
  });
});
