import { screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { renderRoute } from "@jupiter/core/testing/render";
import { itExplainsLoadErrors } from "@jupiter/core/testing/route-page";
import { locationOf } from "@jupiter/core/testing/route-cases";
import { tagRequestWithIdentity } from "@jupiter/core/infra/telemetry/sentry/sentry-tags";
import { GlobalPropertiesContext } from "@jupiter/core/config-client";
import { aScoreOverview } from "@jupiter/core/gamification/testing/score";
import { aStreakOverview } from "@jupiter/core/gamification/testing/streak";
import { saveDeviceCookie } from "@jupiter/core/users/sub/device/device-cookie.server";
import { registerDevice } from "@jupiter/core/users/sub/device/register-device.server";
import { aUser } from "@jupiter/core/users/testing/user";
import { aWorkspace } from "@jupiter/core/workspaces/testing/workspace";
import {
  Hosting,
  JupiterCommerceBackend,
  UserRole,
} from "@jupiter/webapi-client";
import { type ReactNode, useContext } from "react";

import * as page from "~/routes/app/workspace";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

vi.mock("~/logic/config.server", () => ({
  SERVICE_PROPERTIES: { sessionCookieSecure: true },
}));

vi.mock("@jupiter/core/users/sub/device/register-device.server", () => ({
  registerDevice: vi.fn(async () => null),
}));

vi.mock(
  "@jupiter/core/infra/telemetry/sentry/sentry-tags",
  async (importOriginal) => ({
    ...(await importOriginal<object>()),
    tagRequestWithIdentity: vi.fn(),
  }),
);

const PATH = "/app/workspace";
const USER = { ref_id: "ada", verified: true };
const WORKSPACE = { ref_id: "w" };

function revalidates(nextUrl: string, formAction?: string) {
  return page.shouldRevalidate({
    nextUrl: new URL(nextUrl, "http://localhost"),
    formAction,
  } as never);
}

describe("the workspace", () => {
  it.each([
    ["no one", {}, "/app/lifecycle/init/local/create-user"],
    [
      "one not verified",
      { user: { verified: false } },
      "/app/lifecycle/email-verification/verify",
    ],
    [
      "one without a workspace",
      { user: USER },
      "/app/lifecycle/init/create-workspace",
    ],
  ])("sends %s on in the lifecycle", async (_who, info, to) => {
    apiClient.application.loadTopLevelInfo.mockResolvedValue({
      hosting: "hosted-global",
      needs_first_user: false,
      ...info,
    } as never);

    expect(locationOf(await page.loader(loaderArgs(PATH)))).toBe(to);
  });

  function everythingLoads() {
    apiClient.application.loadTopLevelInfo.mockResolvedValue({
      user: USER,
      workspace: WORKSPACE,
      user_feature_flag_controls: { u: 1 },
      workspace_feature_flag_controls: { w: 1 },
      user_avatar_url: null,
      user_linked_auth_methods: ["local"],
      user_score_overview: { daily: 1 },
      user_streak_overview: { today: "2026-06-15" },
      access: { mode: "full" },
    } as never);
    apiClient.tags.tagFind.mockResolvedValue({
      tags: [{ ref_id: "t" }],
    } as never);
    apiClient.contacts.contactFind.mockResolvedValue({
      contacts: [{ ref_id: "c" }],
    } as never);
    apiClient.application.getSummaries.mockResolvedValue({
      access_invites: [{}, {}],
      access_requests: [{}],
    } as never);
  }

  async function load(args = loaderArgs(PATH)) {
    const loaded = await page.loader(args);
    if (loaded instanceof Response) {
      throw new Error("The workspace sent us elsewhere");
    }
    return loaded;
  }

  it("registers the device it is opened on, and keeps what it is told", async () => {
    everythingLoads();
    vi.mocked(registerDevice).mockResolvedValueOnce("device=1");
    const args = loaderArgs(PATH);

    const loaded = await load(args);

    expect(loaded.init?.headers).toEqual({ "Set-Cookie": "device=1" });
    expect(registerDevice).toHaveBeenCalledWith(
      args.request,
      apiClient,
      USER,
      true,
    );
  });

  it("says which push address the WebAPI was last told of", async () => {
    everythingLoads();
    const args = loaderArgs(PATH);
    args.request.headers.set(
      "Cookie",
      (await saveDeviceCookie({ pushed: "mark" }, true)).split(";")[0],
    );

    expect((await load(args)).data.pushAddressMark).toBe("mark");
  });

  it("loads what every page of the workspace needs", async () => {
    everythingLoads();

    const loaded = await load();

    expect(loaded.init).toBeNull();
    expect(loaded.data).toEqual({
      userFeatureFlagControls: { u: 1 },
      workspaceFeatureFlagControls: { w: 1 },
      user: USER,
      userAvatarUrl: undefined,
      userLinkedAuthMethods: ["local"],
      userScoreOverview: { daily: 1 },
      userStreakOverview: { today: "2026-06-15" },
      access: { mode: "full" },
      workspace: WORKSPACE,
      allTags: [{ ref_id: "t" }],
      allContacts: [{ ref_id: "c" }],
      collaborationCount: 3,
      pushAddressMark: undefined,
    });
    // The progress reporter is off, so its token is not asked for.
    expect(
      apiClient.application.loadProgressReporterToken,
    ).not.toHaveBeenCalled();
    expect(tagRequestWithIdentity).toHaveBeenCalledWith({
      userId: "ada",
      workspaceId: "w",
    });
  });

  it.each([
    ["/app/workspace/chores?invalidateTopLevel=true", undefined, true],
    [
      "/app/workspace/chores",
      "/app/workspace/core/collaboration/invites",
      true,
    ],
    ["/app/workspace/chores", "/app/workspace/core/access/a", true],
    ["/app/workspace/chores", "/app/workspace/chores/c", false],
    ["/app/workspace/chores", undefined, false],
  ])("loads again for %s after %s: %s", (nextUrl, formAction, expected) => {
    expect(revalidates(nextUrl, formAction)).toBe(expected);
  });
});

describe("the workspace, shown", () => {
  beforeEach(() => {
    // The release check asks the server whether a newer version is out.
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => ({ json: async () => ({}) }) as Response),
    );
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  function withGlobals(overrides: {
    commerceBackend?: JupiterCommerceBackend;
    hosting?: Hosting;
  }) {
    return function Globals({ children }: { children: ReactNode }) {
      const defaults = useContext(GlobalPropertiesContext);
      return (
        <GlobalPropertiesContext.Provider value={{ ...defaults, ...overrides }}>
          {children}
        </GlobalPropertiesContext.Provider>
      );
    };
  }

  function show(
    options: {
      phone?: boolean;
      user?: Parameters<typeof aUser>[0];
      globals?: Parameters<typeof withGlobals>[0];
    } = {},
  ) {
    const user = aUser({ name: "Ada" as never, ...options.user });
    return renderRoute(page, {
      path: "/app/workspace",
      phone: options.phone,
      wrapper: withGlobals(options.globals ?? {}),
      loaderData: {
        userFeatureFlagControls: {},
        workspaceFeatureFlagControls: {},
        user,
        userAvatarUrl: undefined,
        userLinkedAuthMethods: [],
        userScoreOverview: aScoreOverview(),
        userStreakOverview: aStreakOverview(),
        access: undefined,
        workspace: aWorkspace([]),
        allTags: [],
        allContacts: [],
        collaborationCount: 2,
      },
      children: [{ index: true, Component: () => <p>The home page</p> }],
    });
  }

  function menuItems() {
    return screen.getAllByRole("menuitem").map((i) => i.textContent);
  }

  it("shows the page under it, and sizes itself to the window", async () => {
    show();

    expect(await screen.findByText("The home page")).toBeTruthy();
    expect(document.documentElement.style.getPropertyValue("--vh")).not.toBe(
      "",
    );
  });

  it("opens the account menu, with the links to the workspace's own pages", async () => {
    const { user } = show();

    await user.click(
      await screen.findByRole("button", { name: "Account menu" }),
    );

    expect(menuItems()).toEqual([
      expect.stringMatching(/^Task 25 days Habit 5 days/u),
      expect.stringMatching(/^Today:/u),
      "Account",
      "Access",
      "Settings",
      "Terms of Service",
      "Privacy Policy",
      "Logout",
    ]);
    expect(
      screen.getByRole("menuitem", { name: "Settings" }).getAttribute("href"),
    ).toBe("/app/workspace/settings");
  });

  it("offers billing where it is sold, and the admin pages to an admin", async () => {
    const { user } = show({
      user: { role: UserRole.ADMIN },
      globals: {
        commerceBackend: JupiterCommerceBackend.STRIPE,
        hosting: Hosting.SELF_HOSTED,
      },
    });

    await user.click(
      await screen.findByRole("button", { name: "Account menu" }),
    );

    expect(menuItems()).toContain("Billing");
    expect(menuItems()).toContain("Admin");
  });

  it("keeps the admin pages from an admin of the hosted service", async () => {
    const { user } = show({
      user: { role: UserRole.ADMIN },
      globals: { hosting: Hosting.HOSTED_GLOBAL },
    });

    await user.click(
      await screen.findByRole("button", { name: "Account menu" }),
    );

    expect(menuItems()).not.toContain("Admin");
  });

  it("puts collaboration, the community and help in the menu on a phone", async () => {
    const { user } = show({ phone: true });

    await user.click(
      await screen.findByRole("button", { name: "Account menu" }),
    );

    expect(menuItems()).toEqual(
      expect.arrayContaining(["2Collaboration", "Community", "Help"]),
    );
    await user.click(screen.getByRole("menuitem", { name: /Collaboration/u }));
    expect(screen.queryByRole("menuitem")).toBeNull();
  });

  it("signs out with a post", async () => {
    const { user } = show();

    await user.click(
      await screen.findByRole("button", { name: "Account menu" }),
    );
    const logout = screen.getByRole("menuitem", { name: "Logout" });

    expect(logout.getAttribute("type")).toBe("submit");
    const form = document.getElementById(logout.getAttribute("form")!);
    expect(form?.getAttribute("method")).toBe("post");
    expect(form?.getAttribute("action")).toBe("/app/lifecycle/logout");
  });

  it.each([true, false])(
    "shows the streak and score in its top bar",
    async (phone) => {
      show({ phone });

      expect(
        await screen.findByRole("link", {
          name: "Streak: 25 days, 5 with a habit. Score today: 12",
        }),
      ).toBeTruthy();
      // The score is not on the account's picture as well.
      expect(
        screen.getByRole("button", { name: "Account menu" }).textContent,
      ).not.toContain("12");
    },
  );

  it("opens the search from the phone's top bar", async () => {
    const { user } = show({ phone: true });

    await user.click(await screen.findByRole("button", { name: "Search" }));

    expect(await screen.findByRole("dialog")).toBeTruthy();
  });

  it("opens the search from the big screen's command bar", async () => {
    const { user } = show();

    await user.click(await screen.findByRole("button", { name: "Search" }));

    expect(await screen.findByRole("dialog")).toBeTruthy();
  });

  it("opens and closes the drawer on a phone", async () => {
    const { user } = show({ phone: true });

    await user.click(
      await screen.findByRole("button", { name: "Open the menu" }),
    );
    expect(await screen.findByRole("dialog", { name: "Main" })).toBeTruthy();

    await user.keyboard("{Escape}");
    await expect
      .poll(() => screen.queryByRole("dialog", { name: "Main" }))
      .toBeNull();
  });

  it("loads the editor's styles", () => {
    expect(page.links()).toEqual([
      { rel: "stylesheet", href: expect.any(String) },
    ]);
  });

  itExplainsLoadErrors(page, {
    path: "/app/workspace",
    error: "There was an error loading the workspace! Please try again!",
  });
});
