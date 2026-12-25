import { afterEach, describe, expect, it, vi } from "vitest";

import { strataActivateHintTarget } from "#/core/infra/component/layout/strata-activate-hint-target";

function el<T extends HTMLElement>(id: string): T {
  return document.getElementById(id) as T;
}

describe("strataActivateHintTarget", () => {
  afterEach(() => {
    vi.restoreAllMocks();
    document.body.innerHTML = "";
  });

  it("puts the caret at the end of a field or a note", () => {
    document.body.innerHTML = `
      <input id="input" value="Walk">
      <textarea id="area">Run far</textarea>
      <div contenteditable="true" id="note">Notes</div>`;

    strataActivateHintTarget(el("input"));
    expect(document.activeElement?.id).toBe("input");
    expect(el<HTMLInputElement>("input").selectionStart).toBe(4);

    strataActivateHintTarget(el("area"));
    expect(el<HTMLTextAreaElement>("area").selectionStart).toBe(7);

    strataActivateHintTarget(el("note"));
    expect(document.activeElement?.id).toBe("note");
    expect(window.getSelection()!.getRangeAt(0).collapsed).toBe(true);
  });

  it("opens the picker of a select or a date", () => {
    document.body.innerHTML = `<select id="select"></select><input type="date" id="date">`;
    const shown: string[] = [];
    for (const id of ["select", "date"]) {
      el<HTMLInputElement>(id).showPicker = () => {
        shown.push(id);
      };
    }

    strataActivateHintTarget(el("select"));
    strataActivateHintTarget(el("date"));

    expect(shown).toEqual(["select", "date"]);
  });

  it("presses anything else as a click does", () => {
    document.body.innerHTML = `<button id="button"></button><input type="checkbox" id="check">`;
    const seen: string[] = [];
    for (const type of ["mousedown", "mouseup", "click"]) {
      el("button").addEventListener(type, () => seen.push(type));
    }

    strataActivateHintTarget(el("button"));
    strataActivateHintTarget(el("check"));

    expect(seen).toEqual(["mousedown", "mouseup", "click"]);
    expect(document.activeElement?.id).toBe("check");
    expect(el<HTMLInputElement>("check").checked).toBe(true);
  });

  it("opens a link in a tab of its own when asked", () => {
    document.body.innerHTML = `<div id="card"><a href="/habits/3">Walk</a></div><button id="button"></button>`;
    const open = vi.spyOn(window, "open").mockReturnValue(null);
    const clicked = vi.fn();
    el("button").addEventListener("click", clicked);

    strataActivateHintTarget(el("card"), { newTab: true });
    strataActivateHintTarget(el("button"), { newTab: true });

    expect(open).toHaveBeenCalledWith(
      expect.stringMatching(/\/habits\/3$/u),
      "_blank",
      "noopener,noreferrer",
    );
    expect(clicked).toHaveBeenCalledTimes(1);
  });
});
