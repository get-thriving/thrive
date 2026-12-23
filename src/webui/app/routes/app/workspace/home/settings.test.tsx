// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { expectPost } from "@jupiter/core/testing/route-cases";
import { HomeTabTarget } from "@jupiter/webapi-client";
import { openDefaultBranch } from "@jupiter/core/infra/open-default-branch.server";

import { action, loader } from "~/routes/app/workspace/home/settings";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

vi.mock("@jupiter/core/infra/open-default-branch.server", () => ({
  openDefaultBranch: vi.fn(),
}));

const PATH = "/app/workspace/home/settings";

function tab(refId: string, target: HomeTabTarget) {
  return { ref_id: refId, target };
}

function withTabs(tabs: unknown[], order: Record<string, string[]>) {
  const homeConfig = { order_of_tabs: order };
  apiClient.home.homeConfigLoad.mockResolvedValue({
    home_config: homeConfig,
    tabs,
  } as never);
  return homeConfig;
}

describe("the home settings", () => {
  it("loads the home's tabs", async () => {
    const homeConfig = withTabs([tab("a", HomeTabTarget.BIG_SCREEN)], {});

    expect(await loader(loaderArgs(PATH))).toEqual({
      homeConfig,
      tabs: [tab("a", HomeTabTarget.BIG_SCREEN)],
    });
  });

  it("opens first the first tab for a big screen, in the order set for them", async () => {
    withTabs(
      [
        tab("s1", HomeTabTarget.SMALL_SCREEN),
        tab("b1", HomeTabTarget.BIG_SCREEN),
        tab("b2", HomeTabTarget.BIG_SCREEN),
      ],
      {
        [HomeTabTarget.BIG_SCREEN]: ["b2", "b1"],
        [HomeTabTarget.SMALL_SCREEN]: ["s1"],
      },
    );

    await loader(loaderArgs(PATH));

    const [, , trunk, pick] = vi.mocked(openDefaultBranch).mock.calls[0];
    expect(trunk).toBe(PATH);
    expect(pick("2026-06-15" as never, "u")).toBe(`${PATH}/tabs/b2`);
  });

  it("opens a tab for a small screen when there is none for a big one, and nothing when there is none", async () => {
    withTabs([tab("s1", HomeTabTarget.SMALL_SCREEN)], {
      [HomeTabTarget.BIG_SCREEN]: [],
      [HomeTabTarget.SMALL_SCREEN]: ["s1"],
    });
    await loader(loaderArgs(PATH));
    withTabs([], {
      [HomeTabTarget.BIG_SCREEN]: [],
      [HomeTabTarget.SMALL_SCREEN]: [],
    });
    await loader(loaderArgs(PATH));

    const picks = vi
      .mocked(openDefaultBranch)
      .mock.calls.map(([, , , pick]) => pick("2026-06-15" as never, "u"));
    expect(picks).toEqual([`${PATH}/tabs/s1`, undefined]);
  });

  it.each([
    ["reorder-big-screen-tab", HomeTabTarget.BIG_SCREEN],
    ["reorder-small-screen-tab", HomeTabTarget.SMALL_SCREEN],
  ])("does %s", async (intent, target) => {
    await expectPost(action, {
      path: PATH,
      form: {
        intent: `${intent}:${JSON.stringify({ refId: "b", newOrderOfTabs: ["b", "a"] })}`,
      },
      calls: "home.reorderTabs",
      with: { target, order_of_tabs: ["b", "a"] },
      to: PATH,
    });
  });
});
