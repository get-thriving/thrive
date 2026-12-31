import { describe, expect, it } from "vitest";

import { OS_COLOR_SCHEME_COOKIE_NAME } from "#/core/infra/names";
import { readOsColorScheme } from "#/core/infra/os-color-scheme";

describe("readOsColorScheme", () => {
  it("reads the scheme the device last said", () => {
    expect(readOsColorScheme(`${OS_COLOR_SCHEME_COOKIE_NAME}=dark`)).toBe(
      "dark",
    );
    expect(
      readOsColorScheme(`a=1; ${OS_COLOR_SCHEME_COOKIE_NAME}=light; b=2`),
    ).toBe("light");
  });

  it("is nothing before the device has said", () => {
    expect(readOsColorScheme(null)).toBeNull();
    expect(readOsColorScheme("a=1")).toBeNull();
    expect(
      readOsColorScheme(`${OS_COLOR_SCHEME_COOKIE_NAME}=purple`),
    ).toBeNull();
    expect(
      readOsColorScheme(`x${OS_COLOR_SCHEME_COOKIE_NAME}=dark`),
    ).toBeNull();
  });
});
