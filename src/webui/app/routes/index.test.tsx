// @vitest-environment node
import { describe, expect, it } from "vitest";

import { loader, shouldRevalidate } from "~/routes/index";

describe("the site's front page", () => {
  it("opens the app", async () => {
    expect((await loader()).headers.get("Location")).toBe("/app");
  });

  it("never loads again", () => {
    expect(shouldRevalidate({} as never)).toBe(false);
  });
});
