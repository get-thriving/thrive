import { afterEach, describe, expect, it } from "vitest";

import {
  strataEnterName,
  strataNameField,
} from "#/core/infra/component/layout/strata-enter-name";

function root(): HTMLElement {
  return document.getElementById("root")!;
}

describe("going into the name of an entity", () => {
  afterEach(() => {
    document.body.innerHTML = "";
  });

  it("finds the root's own name field that can be written in", () => {
    document.body.innerHTML = `
      <section data-strata-column id="root">
        <input name="name" disabled id="disabled">
        <input name="name" readonly id="readonly">
        <div data-strata-section><input name="name" id="nested"></div>
        <textarea name="name" id="own"></textarea>
      </section>`;

    expect(strataNameField(root(), true)?.id).toBe("own");
    expect(strataNameField(root(), false)?.id).toBe("nested");
  });

  it("goes in with the caret at the end, out of a password manager's way", () => {
    document.body.innerHTML = `
      <section data-strata-column id="root"><input name="name" value="Walk" id="field"></section>`;
    const field = document.getElementById("field") as HTMLInputElement;

    expect(strataEnterName(root())).toBe(true);

    expect(document.activeElement).toBe(field);
    expect(field.selectionStart).toBe(4);
    expect(field.getAttribute("autocomplete")).toBe("off");
    expect(field.getAttribute("data-1p-ignore")).toBe("true");
  });

  it("says when there is no name to go into", () => {
    document.body.innerHTML =
      '<section data-strata-column id="root"></section>';

    expect(strataEnterName(root())).toBe(false);
  });
});
