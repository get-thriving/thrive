import { describe, expect, it } from "vitest";

import {
  constructFieldErrorName,
  constructFieldName,
} from "#/core/infra/field-names";

describe("field names", () => {
  it("prefixes a field's name in camel case", () => {
    expect(constructFieldName("habit", "name")).toBe("habitName");
    expect(constructFieldName(undefined, "name")).toBe("name");
    expect(constructFieldName("", "name")).toBe("name");
  });

  it("names a field's error as the WebAPI does", () => {
    expect(constructFieldErrorName("habit", "name")).toBe("/habit_name");
    expect(constructFieldErrorName(undefined, "name")).toBe("/name");
  });
});
