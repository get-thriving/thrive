// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { expectPost, locationOf } from "@jupiter/core/testing/route-cases";

import { action, loader } from "~/routes/app/workspace/home/settings/tabs/$id";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/home/settings/tabs/t";
const PARAMS = { id: "t" };

describe("a home tab", () => {
  it("loads it, the archived ones too", async () => {
    apiClient.home.homeTabLoad.mockResolvedValue({
      tab: { ref_id: "t" },
      widgets: [],
    } as never);

    expect(await loader(loaderArgs(`${PATH}?action=add`, PARAMS))).toEqual({
      tab: { ref_id: "t" },
      widgets: [],
    });
    expect(apiClient.home.homeTabLoad).toHaveBeenCalledWith({
      ref_id: "t",
      allow_archived: true,
    });
  });

  it("is ready to add a widget when it is opened without saying what for", async () => {
    expect(locationOf(await loader(loaderArgs(`${PATH}?row=1`, PARAMS)))).toBe(
      `${PATH}?row=1&action=add`,
    );
  });

  it("is ready to move the widget it is opened on", async () => {
    expect(
      locationOf(
        await loader(
          loaderArgs(`${PATH}/widgets/w`, { ...PARAMS, widgetId: "w" }),
        ),
      ),
    ).toBe(`${PATH}/widgets/w?action=move`);
  });

  it.each([
    ["archive", "home.homeTabArchive"],
    ["remove", "home.homeTabRemove"],
  ])("does %s and goes back to the settings", async (intent, calls) => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent },
      calls,
      with: { ref_id: "t" },
      to: "/app/workspace/home/settings",
    });
  });
});
