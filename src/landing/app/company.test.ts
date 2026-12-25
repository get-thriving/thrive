import { describe, expect, it } from "vitest";

import { company } from "~/company";

describe("the company", () => {
  it("is what the build was given", () => {
    expect(company).toEqual({
      name: "Example Ltd",
      id: "12345678",
      address: "1 Example Street, Example City",
    });
  });
});
