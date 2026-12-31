// @vitest-environment node
import { describe, expect, it } from "vitest";
import { encodeRenderFixReturnTo } from "@jupiter/core/infra/render-fix-return-to";
import { loaderArgs } from "@jupiter/core/testing/route-args";

import { loader } from "~/routes/render-fix";

function returnToFor(path: string) {
  return loader(
    loaderArgs(`/publish/render-fix?returnTo=${encodeRenderFixReturnTo(path)}`),
  );
}

describe("the page that mends a page which did not render", () => {
  it("links back to the page, without the basename the router adds itself", async () => {
    expect(await returnToFor("/publish/metric/ext?x=1")).toEqual({
      returnTo: "/metric/ext?x=1",
    });
  });

  it("links back to a path that has no basename as it is", async () => {
    expect(await returnToFor("/metric/ext")).toEqual({
      returnTo: "/metric/ext",
    });
  });

  it("does not link to another site", async () => {
    expect(await returnToFor("https://evil.example.org/")).toEqual({
      returnTo: "/",
    });
  });

  it("does not take a path that only starts like the basename", async () => {
    expect(await returnToFor("/publisher/x")).toEqual({
      returnTo: "/publisher/x",
    });
  });
});
