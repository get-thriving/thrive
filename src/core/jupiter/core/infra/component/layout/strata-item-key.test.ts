import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { strataItemKey } from "#/core/infra/component/layout/strata-item-key";

function key(): KeyboardEvent {
  return new KeyboardEvent("keydown", { cancelable: true });
}

function el(id: string): HTMLElement {
  return document.getElementById(id)!;
}

describe("strataItemKey", () => {
  beforeEach(() => {
    document.body.innerHTML = `
      <section data-strata-column>
        <div data-strata-section tabindex="-1" id="section">
          <div data-strata-item tabindex="0" id="a"><a href="#a">A</a></div>
          <div data-strata-item tabindex="0" id="b"><a href="#b">B</a></div>
        </div>
        <div data-strata-section tabindex="-1" id="note"><div contenteditable="true" id="text">x</div></div>
        <div data-strata-section tabindex="-1" id="empty"></div>
      </section>`;
    for (const item of document.querySelectorAll<HTMLElement>(
      "[data-strata-item]",
    )) {
      item.scrollIntoView = () => {};
    }
  });

  afterEach(() => {
    document.body.innerHTML = "";
  });

  it("moves between the items, stopping at the ends", () => {
    el("a").focus();

    expect(strataItemKey(key(), "next", el("section"), "section")).toBe(true);
    expect(document.activeElement?.id).toBe("b");
    expect(strataItemKey(key(), "next", el("section"), "section")).toBe(true);
    expect(document.activeElement?.id).toBe("b");
    strataItemKey(key(), "previous", el("section"), "section");
    expect(document.activeElement?.id).toBe("a");
  });

  it("opens the item with the focus, and says which", () => {
    el("b").focus();
    const opened = vi.fn();
    const followed: string[] = [];
    el("b")
      .querySelector("a")!
      .addEventListener("click", (event) => {
        event.preventDefault();
        followed.push("b");
      });

    expect(strataItemKey(key(), "open", el("section"), "section", opened)).toBe(
      true,
    );
    expect(followed).toEqual(["b"]);
    expect(opened).toHaveBeenCalledWith(el("b"));
  });

  it("goes into a section's list by e, when the section has the focus", () => {
    el("section").focus();
    const event = key();

    expect(strataItemKey(event, "items", el("section"), "section")).toBe(true);
    expect(event.defaultPrevented).toBe(true);
    expect(document.activeElement?.id).toBe("a");
  });

  it("goes into a column's list by j to the first and k to the last", () => {
    expect(strataItemKey(key(), "previous", el("section"), "column")).toBe(
      true,
    );
    expect(document.activeElement?.id).toBe("b");
  });

  it("goes into a note where there is no list", () => {
    el("note").focus();

    expect(strataItemKey(key(), "items", el("note"), "section")).toBe(true);
    expect(document.activeElement?.id).toBe("text");
  });

  it("leaves the other keys to the stack, and takes e even with nothing to do", () => {
    el("empty").focus();

    expect(strataItemKey(key(), "next", el("section"), "section")).toBe(false);
    expect(strataItemKey(key(), "open", el("empty"), "section")).toBe(false);
    const event = key();
    expect(strataItemKey(event, "items", el("empty"), "section")).toBe(true);
    expect(event.defaultPrevented).toBe(false);
    expect(strataItemKey(key(), "items", undefined, "section")).toBe(true);
  });
});
