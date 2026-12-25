import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { renderRoute } from "@jupiter/core/testing/render";

import * as page from "~/routes/app/render-fix";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

function encoded(path: string) {
  return Buffer.from(path).toString("base64url");
}

describe("the page that fixes a stale render", () => {
  it("goes back to the page on this site it came from", async () => {
    expect(
      await page.loader(
        loaderArgs(
          `/app/render-fix?returnTo=${encoded("/app/workspace/chores?x=1")}`,
        ),
      ),
    ).toEqual({ returnTo: "/app/workspace/chores?x=1" });
  });

  it("goes back nowhere off this site", async () => {
    const result = await page.loader(
      loaderArgs(`/app/render-fix?returnTo=${encoded("//evil.example.com/")}`),
    );

    expect(result.returnTo).not.toContain("evil");
    expect(result.returnTo.startsWith("/")).toBe(true);
  });
});

describe("the page that fixes a stale render, shown", () => {
  it("says it recovered, and links back to where it came from", async () => {
    renderRoute(page, {
      path: "/app/render-fix",
      loaderData: { returnTo: "/app/workspace/chores?x=1" },
    });

    expect(
      await screen.findByText(
        "There seems to have been some application error.",
      ),
    ).toBeTruthy();
    expect(
      screen.getByRole("link", { name: "Return" }).getAttribute("href"),
    ).toBe("/app/workspace/chores?x=1");
  });
});
