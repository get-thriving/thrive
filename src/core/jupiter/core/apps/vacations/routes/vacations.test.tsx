// @vitest-environment node
import { describe, expect, it } from "vitest";

import {
  loader,
  shouldRevalidate,
} from "#/core/apps/vacations/routes/vacations";
import { loaderArgs } from "#/core/testing/route-args";
import { locationOf } from "#/core/testing/route-cases";

describe("the vacations app", () => {
  it.each(["/app/workspace/apps/vacations", "/app/workspace/apps/vacations/"])(
    "opens on the vacations from %s",
    async (path) => {
      expect(locationOf(await loader(loaderArgs(path)))).toBe(
        "/app/workspace/apps/vacations/vacation",
      );
    },
  );

  it("stays on a page inside it", async () => {
    expect(
      await loader(loaderArgs("/app/workspace/apps/vacations/wish-list")),
    ).toEqual({});
  });

  it("checks again only when going to the app itself", () => {
    const at = (path: string) =>
      shouldRevalidate({
        nextUrl: new URL(path, "http://localhost"),
      } as never);

    expect(at("/app/workspace/apps/vacations")).toBe(true);
    expect(at("/app/workspace/apps/vacations/wish-list")).toBe(false);
  });
});
