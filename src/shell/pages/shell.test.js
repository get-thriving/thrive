import { describe, expect, it } from "vitest";

import { SHELL_CONFIG, isSameOrigin } from "./shell.js";

describe("what the pages know of their shell", () => {
  it("are the settings of the app's build", () => {
    expect(SHELL_CONFIG).toMatchObject({
      clientVersion: "1.2.3",
      allowHttp: true,
    });
  });

  it("tells two URLs of one server from two servers", () => {
    expect(
      isSameOrigin("https://app.example.org/a", "https://app.example.org/b?c"),
    ).toBe(true);
    expect(
      isSameOrigin("https://app.example.org", "https://app.example.org:8443"),
    ).toBe(false);
    expect(
      isSameOrigin("http://app.example.org", "https://app.example.org"),
    ).toBe(false);
  });
});
