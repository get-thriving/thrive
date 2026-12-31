import { afterEach, describe, expect, it } from "vitest";

import {
  STRATA_QUIET_KEYS_CONTEXT,
  strataKeysContextFromPage,
} from "#/core/infra/component/layout/strata-keys-context-from-page";
import type { StrataPlacedSlot } from "#/core/infra/strata/strata-layout-for";

const SLOTS = [
  { key: "list", subject: 0, focused: false, state: "open" },
  { key: "leaf", subject: 1, focused: true, state: "open" },
] as unknown as StrataPlacedSlot[];

function el(id: string): HTMLElement {
  return document.getElementById(id)!;
}

describe("strataKeysContextFromPage", () => {
  afterEach(() => {
    document.body.innerHTML = "";
  });

  it("is quiet with no column to act on, but knows the overlay and the map", () => {
    document.body.innerHTML = `
      <section data-strata-column data-strata-column-key="list"></section>
      <section data-strata-column data-strata-column-key="leaf"></section>
      <div data-strata-hints></div>`;

    expect(strataKeysContextFromPage(SLOTS)).toEqual({
      ...STRATA_QUIET_KEYS_CONTEXT,
      overlay: "hints",
      targets: 2,
    });
  });

  it("reads the focused column, its sections and the section with the focus", () => {
    document.body.innerHTML = `
      <section data-strata-column data-strata-column-key="leaf" data-focused="true">
        <header>
          <button data-strata-close></button>
          <button data-strata-menu style="display: contents"></button>
          <span data-strata-position></span>
        </header>
        <div data-strata-section="notes" tabindex="-1" id="notes" data-strata-splittable="true">
          <div data-strata-item tabindex="-1"></div>
          <div data-strata-item tabindex="-1"></div>
        </div>
        <div data-strata-section="fixed" tabindex="-1" data-strata-section-fixed></div>
      </section>`;
    el("notes").focus();

    expect(strataKeysContextFromPage(SLOTS)).toMatchObject({
      overlay: null,
      typing: null,
      focus: "section",
      columns: 2,
      split: false,
      sections: 2,
      collapsible: true,
      splittable: true,
      items: 2,
      editable: false,
      position: true,
      menu: true,
      commands: true,
      closable: true,
      resizable: false,
    });
  });

  it("knows an item has the focus, and a lone column's own list", () => {
    document.body.innerHTML = `
      <section data-strata-column data-strata-column-key="list">
        <div data-strata-item tabindex="-1" id="a"></div>
        <div data-strata-item tabindex="-1"></div>
        <div data-strata-item tabindex="-1"></div>
      </section>`;

    expect(strataKeysContextFromPage(SLOTS.slice(0, 1))).toMatchObject({
      focus: "column",
      items: 3,
      sections: 0,
    });
    el("a").focus();
    expect(strataKeysContextFromPage(SLOTS.slice(0, 1))).toMatchObject({
      focus: "item",
      items: 3,
    });
  });

  it("knows what is typed in, and which overlay is up", () => {
    document.body.innerHTML = `
      <section data-strata-column><input id="field"></section>
      <div data-strata-search><ul data-strata-search-results><li tabindex="-1" id="result"></li></ul></div>`;

    el("field").focus();
    expect(strataKeysContextFromPage([])).toMatchObject({
      typing: "field",
      overlay: "search",
    });
    el("result").focus();
    expect(strataKeysContextFromPage([]).overlay).toBe("search-results");
  });

  it("tells the overlays apart", () => {
    for (const [marker, overlay] of [
      ["data-strata-confirm", "confirm"],
      ["data-strata-app-menu", "apps"],
      ["data-strata-new-menu", "new"],
      ["data-strata-commands-search", "commands-search"],
      ["data-strata-commands-menu", "commands"],
      ["data-strata-map", "map"],
      ["data-strata-find", "find"],
    ]) {
      document.body.innerHTML = `<div ${marker}></div>`;
      expect(strataKeysContextFromPage([]).overlay).toBe(overlay);
    }
  });

  it("goes into a note where a split column has one", () => {
    document.body.innerHTML = `
      <section data-strata-column data-strata-split data-focused="true">
        <div data-strata-section="notes" data-strata-section-split="column"><div contenteditable="true"></div></div>
      </section>`;

    expect(strataKeysContextFromPage([])).toMatchObject({
      split: true,
      sections: 0,
      editable: true,
    });
  });
});
