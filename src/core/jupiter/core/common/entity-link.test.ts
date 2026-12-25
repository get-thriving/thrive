import { describe, expect, it } from "vitest";

import {
  entityLinkStd,
  parseEntityLink,
  parseEntityLinkStd,
} from "#/core/common/entity-link";

describe("entity links", () => {
  it("writes and reads a standard link", () => {
    const link = entityLinkStd("TodoTask", "12");

    expect(link).toBe("TodoTask:std:12");
    expect(parseEntityLinkStd(link)).toEqual({
      theType: "TodoTask",
      refId: "12",
    });
  });

  it("reads the purpose of any link, and a type with colons in it", () => {
    expect(parseEntityLink("a:b:share:7")).toEqual({
      theType: "a:b",
      purpose: "share",
      refId: "7",
    });
  });

  it("refuses a link that is missing a part", () => {
    expect(() => parseEntityLink("TodoTask")).toThrow("Invalid entity link");
    expect(() => parseEntityLink("std:12")).toThrow("Invalid entity link");
    expect(() => parseEntityLink("TodoTask:std:")).toThrow(
      "Invalid entity link",
    );
    expect(() => parseEntityLink(":std:12")).toThrow("Invalid entity link");
  });

  it("refuses a link of another purpose where a standard one is wanted", () => {
    expect(() => parseEntityLinkStd("TodoTask:share:12")).toThrow(
      "Expected entity link purpose std, got share",
    );
  });
});
