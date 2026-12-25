import { describe, expect, it } from "vitest";
import { z } from "zod";

import {
  fixSelectOutputEntityId,
  fixSelectOutputToEnum,
  fixSelectOutputToEnumStrict,
  selectZod,
} from "#/core/common/select-form";

describe("select forms", () => {
  const colours = selectZod(z.enum(["red", "blue"]));

  it("reads a comma separated choice into a list", () => {
    expect(colours.parse("red, blue")).toEqual(["red", "blue"]);
    expect(colours.parse("red")).toEqual(["red"]);
  });

  it("reads nothing chosen as no choice", () => {
    expect(colours.parse(undefined)).toBeUndefined();
    expect(colours.parse("")).toBeUndefined();
    expect(colours.parse("   ")).toBeUndefined();
  });

  it("refuses a choice that is not offered", () => {
    expect(() => colours.parse("red,green")).toThrow();
  });

  it("makes a list of what a select sends", () => {
    expect(fixSelectOutputToEnum(undefined)).toBeUndefined();
    expect(fixSelectOutputToEnum("")).toBeUndefined();
    expect(fixSelectOutputToEnum("red")).toEqual(["red"]);
    expect(fixSelectOutputToEnum(["red", "blue"])).toEqual(["red", "blue"]);

    expect(fixSelectOutputToEnumStrict(undefined)).toEqual([]);
    expect(fixSelectOutputToEnumStrict("")).toEqual([]);
    expect(fixSelectOutputToEnumStrict("red")).toEqual(["red"]);
    expect(fixSelectOutputToEnumStrict(["red"])).toEqual(["red"]);

    expect(fixSelectOutputEntityId(undefined)).toBeUndefined();
    expect(fixSelectOutputEntityId("")).toBeUndefined();
    expect(fixSelectOutputEntityId("12")).toEqual(["12"]);
    expect(fixSelectOutputEntityId(["12", "13"])).toEqual(["12", "13"]);
  });
});
