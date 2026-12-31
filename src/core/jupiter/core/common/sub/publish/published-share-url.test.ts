import { describe, expect, it } from "vitest";

import {
  PUBLISHED_ROUTE_PREFIX,
  publishedShareUrl,
} from "#/core/common/sub/publish/published-share-url";

describe("publishedShareUrl", () => {
  it("joins the published site and the entity, with one slash", () => {
    expect(PUBLISHED_ROUTE_PREFIX).toBe("/publish");
    expect(publishedShareUrl("https://pub.example.com", "abc")).toBe(
      "https://pub.example.com/publish/abc",
    );
    expect(publishedShareUrl("https://pub.example.com/", "abc")).toBe(
      "https://pub.example.com/publish/abc",
    );
  });
});
