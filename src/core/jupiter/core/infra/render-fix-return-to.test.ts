import { describe, expect, it } from "vitest";

import {
  decodeRenderFixReturnTo,
  encodeRenderFixReturnTo,
} from "#/core/infra/render-fix-return-to";

describe("the render fix's way back", () => {
  it("round trips a path and its query, safe in a query string", () => {
    const path = "/app/workspace/apps/todos?filter=a+b&x=~~~>>>";
    const encoded = encodeRenderFixReturnTo(path);

    expect(encoded).toMatch(/^[A-Za-z0-9_-]+$/u);
    expect(decodeRenderFixReturnTo(encoded)).toBe(path);
  });

  it("keeps only a path on this site", () => {
    for (const elsewhere of [
      "https://evil.example.org/",
      "//evil.example.org/",
      "/\\evil.example.org/",
      "javascript:alert(1)",
      "app/workspace",
    ]) {
      expect(decodeRenderFixReturnTo(encodeRenderFixReturnTo(elsewhere))).toBe(
        "/",
      );
    }
  });
});
