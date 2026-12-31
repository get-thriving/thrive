import { afterEach, describe, expect, it } from "vitest";

import { strataSubmitIntent } from "#/core/infra/component/layout/strata-submit-intent";

function submitted(form: HTMLFormElement): Array<string | null> {
  const intents: Array<string | null> = [];
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    intents.push(
      new FormData(form, (event as SubmitEvent).submitter).get("intent") as
        string | null,
    );
  });
  return intents;
}

describe("strataSubmitIntent", () => {
  afterEach(() => {
    document.body.innerHTML = "";
  });

  it("submits the form the action is in, with its intent, and leaves no button", () => {
    document.body.innerHTML = '<form id="f"><span id="from"></span></form>';
    const form = document.getElementById("f") as HTMLFormElement;
    const intents = submitted(form);

    strataSubmitIntent(document.getElementById("from"), "archive");

    expect(intents).toEqual(["archive"]);
    expect(form.querySelector("button")).toBeNull();
  });

  it("submits the form the action names instead", () => {
    document.body.innerHTML =
      '<form id="own"><span id="from"></span></form><form id="named"></form>';
    const own = submitted(document.getElementById("own") as HTMLFormElement);
    const named = submitted(
      document.getElementById("named") as HTMLFormElement,
    );

    strataSubmitIntent(document.getElementById("from"), "save", "named");

    expect(named).toEqual(["save"]);
    expect(own).toEqual([]);
  });

  it("does nothing outside a form", () => {
    expect(() => strataSubmitIntent(null, "save")).not.toThrow();
    expect(() => strataSubmitIntent(null, "save", "missing")).not.toThrow();
  });
});
