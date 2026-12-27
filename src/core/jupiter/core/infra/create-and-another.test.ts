import type { KeyboardEvent } from "react";
import { describe, expect, it, vi } from "vitest";

import {
  CREATE_AND_ANOTHER_INTENT,
  createAnotherLocation,
  createAnotherNonce,
  isCreateAndAnother,
  onCreateNameKeyDown,
} from "#/core/infra/create-and-another";

describe("Create & Another", () => {
  it("is known by its intent", () => {
    expect(isCreateAndAnother(CREATE_AND_ANOTHER_INTENT)).toBe(true);
    expect(isCreateAndAnother("create")).toBe(false);
    expect(isCreateAndAnother(undefined)).toBe(false);
  });

  it("comes back to the page, its query kept and the nonce moved on", () => {
    const first = createAnotherLocation(
      new URL("http://x/app/todos/new?parent=5"),
    );

    expect(first).toBe("/app/todos/new?parent=5&createAnotherNonce=1");
    expect(createAnotherLocation(new URL(`http://x${first}`))).toBe(
      "/app/todos/new?parent=5&createAnotherNonce=2",
    );
  });

  it("starts over from a nonce that is not a count", () => {
    for (const junk of ["abc", "-3", "1.5", "99999999999999999999"]) {
      expect(
        createAnotherLocation(
          new URL(`http://x/new?createAnotherNonce=${junk}`),
        ),
      ).toBe("/new?createAnotherNonce=1");
    }
  });

  it("reads the nonce a page is on, empty before any create", () => {
    expect(
      createAnotherNonce(new URLSearchParams("createAnotherNonce=3")),
    ).toBe("3");
    expect(createAnotherNonce(new URLSearchParams())).toBe("");
  });
});

describe("the keys of a create form's name", () => {
  /** A name box in a form, and the intent each submit of the form had. */
  function aNameInAForm(inForm = true) {
    const form = document.createElement("form");
    const name = document.createElement("input");
    (inForm ? form : document.body).appendChild(name);
    document.body.appendChild(form);
    const intents: Array<string> = [];
    form.addEventListener("submit", (event) => {
      event.preventDefault();
      intents.push((event.submitter as HTMLButtonElement).value);
    });
    return { name, form, intents };
  }

  function press(
    target: HTMLElement,
    key: string,
    modifiers: { metaKey?: boolean; ctrlKey?: boolean } = {},
  ) {
    const preventDefault = vi.fn();
    onCreateNameKeyDown({
      key,
      metaKey: modifiers.metaKey ?? false,
      ctrlKey: modifiers.ctrlKey ?? false,
      currentTarget: target,
      preventDefault,
    } as unknown as KeyboardEvent<HTMLElement>);
    return preventDefault;
  }

  it("makes another on ↵, and opens the one made on ⌘↵ or Ctrl+↵", () => {
    const { name, form, intents } = aNameInAForm();

    expect(press(name, "Enter")).toHaveBeenCalled();
    press(name, "Enter", { metaKey: true });
    press(name, "Enter", { ctrlKey: true });

    expect(intents).toEqual([CREATE_AND_ANOTHER_INTENT, "create", "create"]);
    // The button it submits with is gone again.
    expect(form.querySelector("button")).toBeNull();
  });

  it("leaves other keys, and a box in no form, alone", () => {
    const { name, intents } = aNameInAForm();
    const loose = aNameInAForm(false);

    expect(press(name, "a")).not.toHaveBeenCalled();
    expect(press(loose.name, "Enter")).not.toHaveBeenCalled();

    expect(intents).toEqual([]);
    expect(loose.intents).toEqual([]);
  });
});
