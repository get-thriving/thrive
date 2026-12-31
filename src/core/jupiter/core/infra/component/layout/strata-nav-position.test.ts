import { afterEach, beforeEach, describe, expect, it } from "vitest";

import {
  strataMarkNavPosition,
  strataNavPositionOf,
  strataResumeNavPosition,
} from "#/core/infra/component/layout/strata-nav-position";
import { saveNavPosition } from "#/core/infra/nav-restoration";

function el(id: string): HTMLElement {
  return document.getElementById(id)!;
}

function remembered(): string[] {
  return Array.from(document.querySelectorAll("[data-strata-remembered]")).map(
    (it) => it.id,
  );
}

describe("where the keyboard was in a column", () => {
  beforeEach(() => {
    document.body.innerHTML = `
      <section data-strata-column id="column">
        <div data-strata-scroll data-strata-nav-key="/habits/3" id="scroller">
          <div data-strata-section="notes" tabindex="-1" id="notes"></div>
          <div data-strata-section="items" tabindex="-1" id="items">
            <div data-strata-item tabindex="-1" id="a"><a href="/habits/1" id="link-a">A</a></div>
            <div data-strata-item tabindex="-1" id="b"><button id="press-b">B</button></div>
          </div>
          <div data-strata-section="lent" data-strata-section-lent tabindex="-1" id="lent"></div>
        </div>
      </section>
      <section data-strata-column id="other"><button id="elsewhere"></button></section>`;
    for (const item of document.querySelectorAll<HTMLElement>(
      "[data-strata-item]",
    )) {
      item.scrollIntoView = () => {};
    }
    for (const section of document.querySelectorAll<HTMLElement>(
      "[data-strata-section]",
    )) {
      section.scrollIntoView = () => {};
    }
  });

  afterEach(() => {
    document.body.innerHTML = "";
    window.sessionStorage.clear();
  });

  it("is the section and the item the focus is on or in", () => {
    el("link-a").focus();
    expect(strataNavPositionOf(el("scroller"))).toEqual({
      section: "items",
      item: "/habits/1",
    });

    el("press-b").focus();
    expect(strataNavPositionOf(el("scroller"))).toEqual({
      section: "items",
      item: "#1",
    });

    el("notes").focus();
    expect(strataNavPositionOf(el("scroller"))).toEqual({
      section: "notes",
      item: null,
    });
  });

  it("is nothing for the focus in another column, a lent section, or nowhere", () => {
    el("elsewhere").focus();
    expect(strataNavPositionOf(el("scroller"))).toBeNull();

    el("lent").focus();
    expect(strataNavPositionOf(el("scroller"))).toBeNull();

    el("column").setAttribute("tabindex", "-1");
    el("column").focus();
    expect(strataNavPositionOf(el("scroller"))).toBeNull();
  });

  it("marks what was kept, and goes on from it", () => {
    saveNavPosition("/habits/3", { section: "items", item: "/habits/1" });

    strataMarkNavPosition(el("column"));
    expect(remembered()).toEqual(["a"]);

    expect(strataResumeNavPosition(el("column"), 1)).toBe(true);
    expect(document.activeElement?.id).toBe("b");
  });

  it("goes on from a section that was kept", () => {
    saveNavPosition("/habits/3", { section: "notes", item: null });

    strataMarkNavPosition(el("column"));
    expect(remembered()).toEqual(["notes"]);

    expect(strataResumeNavPosition(el("column"), 1)).toBe(true);
    expect(document.activeElement?.id).toBe("items");
  });

  it("has nothing to go on from when what was kept is gone", () => {
    saveNavPosition("/habits/3", { section: "gone", item: null });

    strataMarkNavPosition(el("column"));
    expect(remembered()).toEqual([]);
    expect(strataResumeNavPosition(el("column"), 1)).toBe(false);
  });
});

describe("a column with a list of its own", () => {
  afterEach(() => {
    document.body.innerHTML = "";
    window.history.replaceState(null, "", "/");
  });

  it("goes on from the item open beside it, or one under it", () => {
    document.body.innerHTML = `
      <section data-strata-column id="column">
        <div data-strata-item tabindex="-1" id="a"><a href="/habits/1">A</a></div>
        <div data-strata-item tabindex="-1" id="b"><a href="/habits/2">B</a></div>
      </section>`;
    for (const item of document.querySelectorAll<HTMLElement>(
      "[data-strata-item]",
    )) {
      item.scrollIntoView = () => {};
    }
    window.history.replaceState(null, "", "/habits/2/notes");

    strataMarkNavPosition(el("column"));
    expect(remembered()).toEqual(["b"]);
    expect(strataResumeNavPosition(el("column"), -1)).toBe(true);
    expect(document.activeElement?.id).toBe("a");
  });
});
