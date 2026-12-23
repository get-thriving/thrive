import { afterEach, describe, expect, it } from "vitest";

import {
  strataEnterEditable,
  strataHasEditable,
} from "#/core/infra/component/layout/strata-enter-editable";

function el(id: string): HTMLElement {
  return document.getElementById(id)!;
}

describe("going into what can be written in", () => {
  afterEach(() => {
    document.body.innerHTML = "";
  });

  it("knows a scope with a note or a name of its own", () => {
    document.body.innerHTML = `
      <div data-strata-section id="note"><div contenteditable="true">x</div></div>
      <div data-strata-section id="name"><input name="name"></div>
      <div data-strata-section id="nested"><div data-strata-section><div contenteditable="true"></div></div></div>
      <div data-strata-section id="none"><p>read only</p></div>`;

    expect(strataHasEditable(el("note"))).toBe(true);
    expect(strataHasEditable(el("name"))).toBe(true);
    expect(strataHasEditable(el("nested"))).toBe(false);
    expect(strataHasEditable(el("none"))).toBe(false);
  });

  it("goes in at the end of what is written", () => {
    document.body.innerHTML = `
      <section data-strata-column id="root">
        <div contenteditable="true" id="first">one</div>
        <div contenteditable="true" id="last">two</div>
      </section>`;

    expect(strataEnterEditable(el("root"))).toBe(true);

    expect(document.activeElement?.id).toBe("last");
    const selection = window.getSelection()!;
    expect(
      selection.anchorNode?.parentElement?.id ?? selection.anchorNode,
    ).toBeTruthy();
    expect(selection.getRangeAt(0).collapsed).toBe(true);
  });

  it("goes in at the match find left", () => {
    document.body.innerHTML = `
      <section data-strata-column id="root">
        <div contenteditable="true" id="first">walk the dog</div>
        <div contenteditable="true" id="last">two</div>
      </section>`;
    const text = el("first").firstChild!;
    const match = document.createRange();
    match.setStart(text, 5);
    match.setEnd(text, 8);

    expect(strataEnterEditable(el("root"), match)).toBe(true);

    expect(document.activeElement?.id).toBe("first");
    const caret = window.getSelection()!.getRangeAt(0);
    expect(caret.startContainer).toBe(text);
    expect(caret.startOffset).toBe(5);
  });

  it("says when there is nothing to go into", () => {
    document.body.innerHTML = `
      <section data-strata-column id="root">
        <div data-strata-section><div contenteditable="true"></div></div>
      </section>`;

    expect(strataEnterEditable(el("root"), null, true)).toBe(false);
  });
});
