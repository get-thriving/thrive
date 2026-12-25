import { AppCore, AppPlatform } from "@jupiter/webapi-client";
import { describe, expect, it, vi } from "vitest";
import { screen, waitFor } from "@testing-library/react";
import { Outlet } from "react-router";
import { DisplayType } from "@jupiter/core/infra/component/use-nested-entities";
import { renderRoute } from "@jupiter/core/testing/render";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);
vi.mock("@jupiter/core/config-server", () => ({
  GLOBAL_PROPERTIES: { publicName: "Thrive", version: "1.2.3" },
}));
vi.mock("~/logic/config.server", () => ({
  SERVICE_PROPERTIES: {},
  serverToClientServiceProperties: (_: unknown, frontDoorInfo: unknown) => ({
    appCore: "published",
    docsUrl: "https://docs.test",
    frontDoorInfo,
  }),
}));

import * as page from "~/routes/publish";

const { loader, shouldRevalidate } = page;

const IPHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X)";

const TOP_LEVEL = {
  user_feature_flag_controls: { k: "user controls" },
  workspace_feature_flag_controls: { k: "workspace controls" },
  default_user_feature_flags: { k: "default user flags" },
  default_workspace_feature_flags: { k: "default workspace flags" },
  default_workspace_name: "Shared things",
};

function load() {
  const args = loaderArgs("/publish/metric/ext");
  args.request.headers.set("User-Agent", IPHONE);
  return loader(args);
}

describe("the shell of every published page", () => {
  it("shows a guest the default user and workspace", async () => {
    apiClient.application.loadTopLevelInfo.mockResolvedValue(
      TOP_LEVEL as never,
    );

    const result = await load();

    expect(apiClient.application.loadTopLevelInfo).toHaveBeenCalledWith({});
    expect(result).toMatchObject({
      userFeatureFlagControls: { k: "user controls" },
      workspaceFeatureFlagControls: { k: "workspace controls" },
      userScoreOverview: null,
      user: { feature_flags: { k: "default user flags" } },
      workspace: {
        name: "Shared things",
        feature_flags: { k: "default workspace flags" },
      },
    });
  });

  it("shows the user and the workspace the WebAPI knows", async () => {
    apiClient.application.loadTopLevelInfo.mockResolvedValue({
      ...TOP_LEVEL,
      user: { k: "user" },
      workspace: { k: "workspace" },
      user_score_overview: { k: "score" },
    } as never);

    expect(await load()).toMatchObject({
      user: { k: "user" },
      workspace: { k: "workspace" },
      userScoreOverview: { k: "score" },
    });
  });

  it("knows the device by its user agent, as no front door cookie is set here", async () => {
    apiClient.application.loadTopLevelInfo.mockResolvedValue(
      TOP_LEVEL as never,
    );

    const result = await load();

    expect(result.serviceProperties).toMatchObject({
      appCore: AppCore.PUBLISHED,
      frontDoorInfo: {
        clientVersion: "1.2.3",
        appPlatform: AppPlatform.MOBILE_IOS,
      },
    });
  });

  it("is loaded again only when asked to", () => {
    const at = (search: string) =>
      shouldRevalidate({
        nextUrl: new URL(`http://localhost/publish/x${search}`),
      } as never);

    expect(at("")).toBe(false);
    expect(at("?invalidateTopLevel=true")).toBe(true);
  });
});

describe("the shell of every published page, shown", () => {
  // A list shared, and one of its items open in a panel next to it.
  const PANELS = [
    {
      path: "smart-list/:externalId",
      handle: { displayType: DisplayType.TRUNK },
      Component: () => (
        <>
          <p>The list</p>
          <Outlet />
        </>
      ),
      children: [
        {
          path: ":itemId",
          handle: { displayType: DisplayType.LEAF },
          Component: () => <p>The item</p>,
        },
      ],
    },
  ];

  async function show(phone: boolean) {
    apiClient.application.loadTopLevelInfo.mockResolvedValue(
      TOP_LEVEL as never,
    );
    // Loaded from a phone; on a computer, what the device is is all that differs.
    const onAPhone = await load();
    const loaderData = phone
      ? onAPhone
      : {
          ...onAPhone,
          serviceProperties: {
            ...onAPhone.serviceProperties,
            frontDoorInfo: {
              ...onAPhone.serviceProperties.frontDoorInfo,
              appPlatform: AppPlatform.DESKTOP_MACOS,
            },
          },
        };
    renderRoute(page, {
      path: "/smart-list/ext/it",
      pattern: "/",
      loaderData,
      children: PANELS,
      phone,
    });
  }

  it("shows the page shared under the app bar, with nothing to go back to", async () => {
    await show(false);

    expect(await screen.findByText("The item")).toBeTruthy();
    expect(screen.getByText("The list")).toBeTruthy();
    expect(
      screen.queryByRole("button", { name: "Back to the previous panel" }),
    ).toBeNull();
  });

  it("goes back a panel on a phone", async () => {
    await show(true);

    const back = await screen.findByRole("button", {
      name: "Back to the previous panel",
    });
    back.click();

    // Back on the list, the first panel, there is nowhere further back.
    await waitFor(() =>
      expect(
        screen.queryByRole("button", { name: "Back to the previous panel" }),
      ).toBeNull(),
    );
  });
});
