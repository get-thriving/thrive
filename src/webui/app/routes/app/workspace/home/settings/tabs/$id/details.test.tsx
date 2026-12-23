// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { expectPost } from "@jupiter/core/testing/route-cases";

import {
  action,
  loader,
} from "~/routes/app/workspace/home/settings/tabs/$id/details";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/home/settings/tabs/t/details";
const PARAMS = { id: "t" };

describe("a home tab's details", () => {
  it("loads the tab, archived or not", async () => {
    apiClient.home.homeTabLoad.mockResolvedValue({
      tab: { ref_id: "t" },
    } as never);

    expect(await loader(loaderArgs(PATH, PARAMS))).toEqual({
      tab: { ref_id: "t" },
    });
    expect(apiClient.home.homeTabLoad).toHaveBeenCalledWith({
      ref_id: "t",
      allow_archived: true,
    });
  });

  it("renames it and goes back to it", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "update", name: "Evening", icon: "🌙" },
      calls: "home.homeTabUpdate",
      with: {
        ref_id: "t",
        name: { should_change: true, value: "Evening" },
        icon: { should_change: true, value: "🌙" },
      },
      to: "/app/workspace/home/settings/tabs/t",
    });
  });

  it.each([
    ["archive", "home.homeTabArchive", "/app/workspace/home/settings/tabs/t"],
    ["remove", "home.homeTabRemove", "/app/workspace/home/settings"],
  ])("does %s", async (intent, calls, to) => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent },
      calls,
      with: { ref_id: "t" },
      to,
    });
  });
});
