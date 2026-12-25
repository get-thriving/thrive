import { describe, expect, it } from "vitest";

import {
  CREATE_AND_ANOTHER_INTENT,
  createAnotherLocation,
  createAnotherNonce,
  isCreateAndAnother,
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
