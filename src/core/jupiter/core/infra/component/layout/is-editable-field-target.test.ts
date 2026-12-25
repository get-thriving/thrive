import { afterEach, describe, expect, it } from "vitest";

import { isEditableFieldTarget } from "#/core/infra/component/layout/is-editable-field-target";

function inPage(html: string, selector: string): Element {
  document.body.innerHTML = html;
  return document.querySelector(selector)!;
}

describe("isEditableFieldTarget", () => {
  afterEach(() => {
    document.body.innerHTML = "";
  });

  it("is a field the user types into, on the page", () => {
    expect(isEditableFieldTarget(inPage("<input id=t>", "#t"))).toBe(true);
    expect(isEditableFieldTarget(inPage("<select id=t></select>", "#t"))).toBe(
      true,
    );
    expect(
      isEditableFieldTarget(
        inPage('<div contenteditable="true"><i id=t>x</i></div>', "#t"),
      ),
    ).toBe(true);
  });

  it("is not a field in a dialog or menu, which have their own way out", () => {
    expect(
      isEditableFieldTarget(
        inPage('<div role="dialog"><input id=t></div>', "#t"),
      ),
    ).toBe(false);
    expect(
      isEditableFieldTarget(
        inPage('<div role="listbox"><input id=t></div>', "#t"),
      ),
    ).toBe(false);
    expect(isEditableFieldTarget(inPage("<button id=t></button>", "#t"))).toBe(
      false,
    );
    expect(isEditableFieldTarget(null)).toBe(false);
  });
});
