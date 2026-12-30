import { screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import { renderRoute } from "@jupiter/core/testing/render";
import {
  itExplainsLoadErrors,
  recordPosts,
} from "@jupiter/core/testing/route-page";
import { expectPost, locationOf } from "@jupiter/core/testing/route-cases";
import {
  ColorScheme,
  KeyboardAction,
  UserAuthMethod,
  UserFeature,
  Hosting,
  JupiterAuthProvider,
  UserRole,
  PushChannel,
} from "@jupiter/webapi-client";
import type { NativeSignInHandlers } from "@jupiter/core/auth/component/lifecycle-oauth-provider-buttons";
import { GlobalPropertiesContext } from "@jupiter/core/config-client";
import { aUser } from "@jupiter/core/users/testing/user";
import { aWebUiSettings } from "@jupiter/core/users/testing/web-ui-settings";
import { currentDeviceId } from "@jupiter/core/users/sub/device/register-device.server";
import { loadNotifications } from "@jupiter/core/notifications/load-notifications.server";
import {
  PUBLIC_KEY,
  stubBrowserPush,
} from "@jupiter/core/notifications/testing/browser-push";
import {
  aNotificationSettings,
  aNotifiedDevice,
} from "@jupiter/core/notifications/testing/notifications";
import { aDevice } from "@jupiter/core/users/sub/device/testing/device";
import type { EntityId } from "@jupiter/webapi-client";
import { useContext, type ReactNode } from "react";

import * as page from "~/routes/app/workspace/account";

const oauth = vi.hoisted(() => ({
  props: { disabled: false } as {
    disabled: boolean;
    nativeSignIn?: NativeSignInHandlers;
  },
}));
vi.mock("~/logic/native-sign-in", () => ({
  useOAuthProviderButtonProps: () => oauth.props,
}));

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

vi.mock("@jupiter/core/notifications/load-notifications.server", () => ({
  loadNotifications: vi.fn(async () => null),
}));

vi.mock("@jupiter/core/users/sub/device/register-device.server", () => ({
  currentDeviceId: vi.fn(async () => undefined),
}));

const PATH = "/app/workspace/account";
const RELOAD = "/app/workspace/account?invalidateTopLevel=true";
const KEEP = { should_change: false };

describe("the account page's loader", () => {
  it("loads the user, their picture, how the app looks for them and their devices", async () => {
    apiClient.users.userLoad.mockResolvedValue({
      user: { ref_id: "ada" },
      user_avatar_url: "/images/a",
    } as never);
    apiClient.users.webUiSettingsLoad.mockResolvedValue({
      web_ui_settings: { color_scheme: ColorScheme.DARK },
    } as never);
    apiClient.users.deviceFind.mockResolvedValue({ devices: [aDevice()] });
    vi.mocked(currentDeviceId).mockResolvedValueOnce("phone");

    expect(await page.loader(loaderArgs(PATH))).toEqual({
      user: { ref_id: "ada" },
      avatarUrl: "/images/a",
      webUiSettings: { color_scheme: ColorScheme.DARK },
      devices: [aDevice()],
      currentDeviceId: "phone",
      notifications: null,
    });
  });

  it("loads when the notifications come, and which devices get them", async () => {
    apiClient.users.userLoad.mockResolvedValue({ user: {} } as never);
    apiClient.users.webUiSettingsLoad.mockResolvedValue({} as never);
    apiClient.users.deviceFind.mockResolvedValue({ devices: [] });
    vi.mocked(loadNotifications).mockResolvedValueOnce({
      notification_settings: aNotificationSettings(),
      devices: [
        aNotifiedDevice(),
        aNotifiedDevice({ device_ref_id: "2", is_connected: false }),
        aNotifiedDevice({ device_ref_id: "3", is_on: false }),
      ],
      channels: [PushChannel.WEB_PUSH],
      web_push_public_key: PUBLIC_KEY,
    });

    expect(await page.loader(loaderArgs(PATH))).toMatchObject({
      notifications: {
        settings: aNotificationSettings(),
        offering: { channels: [PushChannel.WEB_PUSH], publicKey: PUBLIC_KEY },
        notifiedDeviceRefIds: ["1"],
      },
    });
  });
});

describe("the account page's action", () => {
  it.each([
    [
      { row: "name", name: "Ada" },
      {
        name: { should_change: true, value: "Ada" },
        timezone: KEEP,
      },
    ],
    [
      { row: "timezone", timezone: "Europe/Bucharest" },
      {
        name: KEEP,
        timezone: { should_change: true, value: "Europe/Bucharest" },
      },
    ],
  ])("saves the row %o alone, and loads the app again", async (row, with_) => {
    await expectPost(page.action, {
      path: PATH,
      form: { intent: "row", ...row },
      calls: "users.userUpdate",
      with: with_,
      to: RELOAD,
    });
  });

  it.each([
    [
      "habits-of-the-day-time",
      {
        wants_habits_of_the_day: KEEP,
        wants_streak_last_call: KEEP,
        habits_of_the_day_time: { should_change: true, value: "20:00" },
        streak_last_call_time: KEEP,
      },
    ],
    [
      "streak-last-call-time",
      {
        wants_habits_of_the_day: KEEP,
        wants_streak_last_call: KEEP,
        habits_of_the_day_time: KEEP,
        streak_last_call_time: { should_change: true, value: "20:00" },
      },
    ],
    [
      "habits-of-the-day",
      {
        wants_habits_of_the_day: { should_change: true, value: false },
        wants_streak_last_call: KEEP,
        habits_of_the_day_time: KEEP,
        streak_last_call_time: KEEP,
      },
    ],
    [
      "streak-last-call",
      {
        wants_habits_of_the_day: KEEP,
        wants_streak_last_call: { should_change: true, value: false },
        habits_of_the_day_time: KEEP,
        streak_last_call_time: KEEP,
      },
    ],
  ])("saves the row %s alone, and stays", async (row, with_) => {
    apiClient.application.notificationSettingsUpdate.mockResolvedValue(
      null as never,
    );

    expect(
      await page.action(
        actionArgs(PATH, {
          intent: "row",
          row,
          time: "20:00",
          isOn: "false",
        }),
      ),
    ).toEqual({ theType: "no-error-no-data" });
    expect(
      apiClient.application.notificationSettingsUpdate,
    ).toHaveBeenCalledWith(with_);
  });

  it("says what the WebAPI refused about a row", async () => {
    apiClient.users.userUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(
      await page.action(
        actionArgs(PATH, { intent: "row", row: "name", name: "x" }),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });

  it.each([
    [[UserFeature.GAMIFICATION], [UserFeature.GAMIFICATION]],
    [[], []],
  ])("turns on the features %j", async (flags, wire) => {
    await expectPost(page.action, {
      path: PATH,
      form: { intent: "change-feature-flags", featureFlags: flags },
      calls: "users.userChangeFeatureFlags",
      with: { feature_flags: wire },
      to: RELOAD,
    });
  });

  it("saves the colours as their row, and reloads the whole page", async () => {
    await expectPost(page.action, {
      path: PATH,
      form: {
        intent: "row",
        row: "color-scheme",
        colorScheme: ColorScheme.DARK,
      },
      calls: "users.webUiSettingsUpdate",
      with: {
        color_scheme: { should_change: true, value: ColorScheme.DARK },
        use_expanded_rail: KEEP,
        key_bindings: KEEP,
      },
      to: PATH,
    });
  });

  it("saves the expanded sidebar as its row, and loads the app again", async () => {
    await expectPost(page.action, {
      path: PATH,
      form: { intent: "row", row: "expanded-rail", useExpandedRail: "true" },
      calls: "users.webUiSettingsUpdate",
      with: {
        color_scheme: KEEP,
        use_expanded_rail: { should_change: true, value: true },
        key_bindings: KEEP,
      },
      to: RELOAD,
    });
  });

  it("keeps the rail open or shut without leaving the page", async () => {
    const result = await expectPost(page.action, {
      path: PATH,
      form: { intent: "set-expanded-rail", useExpandedRail: "false" },
      calls: "users.webUiSettingsUpdate",
      with: {
        color_scheme: KEEP,
        use_expanded_rail: { should_change: true, value: false },
        key_bindings: KEEP,
      },
      to: null,
    });

    expect((result as Response).status).toBe(204);
  });

  it("saves the key bindings", async () => {
    await expectPost(page.action, {
      path: PATH,
      form: {
        intent: "set-key-bindings",
        keyBindings: JSON.stringify({ next: "n" }),
      },
      calls: "users.webUiSettingsUpdate",
      with: {
        color_scheme: KEEP,
        use_expanded_rail: KEEP,
        key_bindings: { should_change: true, value: { next: "n" } },
      },
      to: RELOAD,
    });
  });

  it("refuses key bindings that are not a map of keys", async () => {
    await expect(
      page.action(
        actionArgs(PATH, { intent: "set-key-bindings", keyBindings: "[1]" }),
      ),
    ).rejects.toBeDefined();
    expect(apiClient.users.webUiSettingsUpdate).not.toHaveBeenCalled();
  });

  it("puts every key binding back", async () => {
    await expectPost(page.action, {
      path: PATH,
      form: { intent: "reset-key-bindings" },
      calls: "users.webUiSettingsResetKeyBindings",
      with: {},
      to: RELOAD,
    });
  });

  it("puts one key binding back, keeping the others", async () => {
    apiClient.users.webUiSettingsLoad.mockResolvedValue({
      web_ui_settings: {
        key_bindings: {
          [KeyboardAction.COLUMN_PREVIOUS]: "y",
          [KeyboardAction.COLUMN_NEXT]: "o",
        },
      },
    } as never);

    await expectPost(page.action, {
      path: PATH,
      form: {
        intent: "reset-key-binding",
        action: KeyboardAction.COLUMN_PREVIOUS,
      },
      calls: "users.webUiSettingsUpdate",
      with: {
        color_scheme: KEEP,
        use_expanded_rail: KEEP,
        key_bindings: {
          should_change: true,
          value: expect.objectContaining({
            [KeyboardAction.COLUMN_PREVIOUS]: "h",
            [KeyboardAction.COLUMN_NEXT]: "o",
          }),
        },
      },
      to: RELOAD,
    });
  });

  it("uploads a new picture", async () => {
    apiClient.users.userAvatarUpload.mockResolvedValue({} as never);
    const body = new FormData();
    body.set("intent", "upload-avatar");
    body.set(
      "picture",
      new File([new Uint8Array([1, 2, 3])], "me.png", { type: "image/png" }),
    );
    const args = actionArgs(PATH, {});
    const request = new Request(args.request.url, { method: "POST", body });

    const result = await page.action({ ...args, request });

    expect(apiClient.users.userAvatarUpload).toHaveBeenCalledWith({
      image_base64: "AQID",
    });
    expect(locationOf(result)).toBe(RELOAD);
  });

  it("refuses an upload with no picture", async () => {
    await expect(
      page.action(
        actionArgs(PATH, { intent: "upload-avatar", picture: "not a file" }),
      ),
    ).rejects.toMatchObject({ status: 400 });
  });

  it("takes the picture off", async () => {
    await expectPost(page.action, {
      path: PATH,
      form: { intent: "clear-avatar" },
      calls: "users.userAvatarClear",
      with: {},
      to: RELOAD,
    });
  });

  it.each([
    ["unlink-local", UserAuthMethod.LOCAL],
    ["unlink-google", UserAuthMethod.GOOGLE],
    ["unlink-apple", UserAuthMethod.APPLE],
  ])("does %s", async (intent, method) => {
    await expectPost(page.action, {
      path: PATH,
      form: { intent },
      calls: "application.unlinkAuthMethod",
      with: { auth_method: method },
      to: RELOAD,
    });
  });

  it("closes the account and leaves the app", async () => {
    await expectPost(page.action, {
      path: PATH,
      form: { intent: "close-account" },
      calls: "application.closeAccount",
      with: {},
      to: "/app/lifecycle/init/local/create-user",
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.application.unlinkAuthMethod.mockRejectedValue(
      makeApiError(
        409,
        validationErrorBody("body", "It is the only way to sign in"),
      ),
    );

    expect(
      await page.action(actionArgs(PATH, { intent: "unlink-local" })),
    ).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});

describe("the account page, shown", () => {
  function withGlobals(overrides: {
    authProvider?: JupiterAuthProvider;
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
      user?: Parameters<typeof aUser>[0];
      linked?: UserAuthMethod[];
      providers?: boolean;
      hosting?: Hosting;
      query?: string;
      // The devices that get notifications, where any are sent.
      notified?: string[];
    } = {},
  ) {
    const posts = recordPosts();
    const natively = recordPosts();
    const user = aUser(options.user);
    const rendered = renderRoute(page, {
      path: `${PATH}${options.query ?? ""}`,
      loaderData: {
        user,
        avatarUrl: null,
        webUiSettings: aWebUiSettings(),
        devices: [aDevice()],
        currentDeviceId: aDevice().device_id,
        notifications: options.notified
          ? {
              settings: aNotificationSettings(),
              offering: {
                channels: [PushChannel.WEB_PUSH],
                publicKey: PUBLIC_KEY,
              },
              notifiedDeviceRefIds: options.notified,
            }
          : null,
      },
      action: posts.action,
      routes: [
        { path: "/app/lifecycle/link/:method/native", action: natively.action },
      ],
      topLevelInfo: {
        user,
        userLinkedAuthMethods: options.linked ?? [UserAuthMethod.LOCAL],
      },
      wrapper: withGlobals({
        authProvider: options.providers
          ? JupiterAuthProvider.LOCAL_GOOGLE_APPLE
          : JupiterAuthProvider.LOCAL,
        hosting: options.hosting ?? Hosting.LOCAL,
      }),
    });
    return { posts, natively, ...rendered };
  }

  function method(name: string) {
    return within(
      screen.getByText(new RegExp(`^${name}`)).parentElement as HTMLElement,
    );
  }

  afterEach(() => {
    vi.unstubAllGlobals();
    oauth.props = { disabled: false };
  });

  it("saves the user's name as a row, with no Save", async () => {
    const { posts, user } = show();

    expect(await screen.findByLabelText("Your Email Address")).toBeDisabled();
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
    const name = screen.getByRole("textbox", { name: "Your Name" });
    await user.clear(name);
    await user.type(name, "Ann{Enter}");

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "name", name: "Ann" });
  });

  it("lists the user's devices, each leading to its own panel", async () => {
    show();

    const device = await screen.findByRole("link", {
      name: /Chrome on Windows/u,
    });
    expect(device).toHaveAttribute("href", `${PATH}/devices/1`);
    expect(within(device).getByText("This device")).toBeTruthy();
  });

  it("has the choices about notifications, and turns them on for this device", async () => {
    stubBrowserPush();
    show({ notified: [] });

    expect(await screen.findByLabelText("Habits of the day time")).toHaveValue(
      "19:00",
    );
    expect(
      screen.getByRole("button", { name: "Turn on notifications" }),
    ).toBeTruthy();
    expect(screen.queryByText("Notifications on")).toBeNull();
  });

  it("marks the devices that get notifications", async () => {
    stubBrowserPush();
    show({ notified: ["1"] });

    expect(await screen.findByText("Notifications on")).toBeTruthy();
    expect(
      screen.queryByRole("button", { name: "Turn on notifications" }),
    ).toBeNull();
  });

  it("says nothing of notifications where none are sent", async () => {
    show();

    await screen.findByText("Your Devices");
    expect(screen.queryByText("Notifications")).toBeNull();
  });

  it("posts no empty name", async () => {
    const { posts, user } = show();

    const name = await screen.findByRole("textbox", { name: "Your Name" });
    await user.clear(name);
    await user.type(name, "{Enter}");

    expect(await screen.findByText(/You need a name/u)).toBeTruthy();
    expect(posts.all).toHaveLength(0);
  });

  it("saves the time zone as its row", async () => {
    const { posts, user } = show();

    const timezone = await screen.findByRole("combobox", {
      name: "Your Timezone",
    });
    await user.clear(timezone);
    await user.type(timezone, "Europe/Bucha");
    await user.click(
      await screen.findByRole("option", { name: "Europe/Bucharest" }),
    );

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "row",
        row: "timezone",
        timezone: "Europe/Bucharest",
      });
  });

  it("saves the colours as their row", async () => {
    const { posts, user } = show();

    await user.click(
      await screen.findByRole("combobox", { name: /Color scheme/u }),
    );
    await user.click(await screen.findByRole("option", { name: "Dark" }));

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "row",
        row: "color-scheme",
        colorScheme: ColorScheme.DARK,
      });
  });

  it("saves the expanded sidebar as its row", async () => {
    const { posts, user } = show();

    await user.click(
      await screen.findByRole("switch", { name: "Expanded sidebar" }),
    );

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "row",
        row: "expanded-rail",
        useExpandedRail: "true",
      });
  });

  it("offers to take the picture off only when there is one", async () => {
    show();
    await screen.findByRole("textbox", { name: "Your Name" });
    expect(screen.queryByRole("button", { name: "Remove picture" })).toBeNull();
  });

  it("takes the picture off", async () => {
    const { posts, user } = show({
      user: { avatar_image_ref_id: "i" as EntityId },
    });

    await user.click(
      await screen.findByRole("button", { name: "Remove picture" }),
    );

    await expect.poll(() => posts.last()).toEqual({ intent: "clear-avatar" });
  });

  it("keeps the one way to sign in, and changes its password", async () => {
    show();

    await screen.findByRole("textbox", { name: "Your Name" });
    const local = method("Email and password");
    expect(local.getByRole("button", { name: "Unlink" })).toBeDisabled();
    expect(
      local.getByRole("link", { name: "Change Password" }).getAttribute("href"),
    ).toBe(`${PATH}/password`);
    expect(screen.queryByText(/^Google/)).toBeNull();
  });

  it("links and unlinks Google and Apple where they are open", async () => {
    const { posts, user } = show({
      providers: true,
      linked: [UserAuthMethod.LOCAL, UserAuthMethod.GOOGLE],
    });

    await screen.findByRole("textbox", { name: "Your Name" });
    expect(
      method("Apple").getByRole("link", { name: "Link" }).getAttribute("href"),
    ).toBe("/app/lifecycle/link/apple/prepare");
    await user.click(method("Google").getByRole("button", { name: "Unlink" }));

    await expect.poll(() => posts.last()).toEqual({ intent: "unlink-google" });
  });

  it("links a password to an account without one", async () => {
    show({ providers: true, linked: [UserAuthMethod.GOOGLE] });

    await screen.findByRole("textbox", { name: "Your Name" });
    expect(
      method("Email and password")
        .getByRole("link", { name: "Link" })
        .getAttribute("href"),
    ).toBe(`${PATH}/password`);
    expect(
      method("Google").getByRole("button", { name: "Unlink" }),
    ).toBeDisabled();
  });

  it("says why linking failed", async () => {
    show({ providers: true, query: "?linkError=Already%20linked" });

    expect(await screen.findByText("Already linked")).toBeTruthy();
  });

  it("offers no links in a mobile app that cannot sign in", async () => {
    oauth.props = { disabled: true };
    show({ providers: true });

    await screen.findByRole("textbox", { name: "Your Name" });
    expect(method("Google").queryByRole("link", { name: "Link" })).toBeNull();
    expect(method("Google").queryByRole("button", { name: "Link" })).toBeNull();
  });

  it.each([
    ["Google", { code: "c", userJson: null }, { code: "c" }],
    [
      "Apple",
      { code: "d", userJson: '{"name":"Ann"}' },
      { code: "d", user: '{"name":"Ann"}' },
    ],
  ])(
    "links %s through the mobile app's own sign in",
    async (name, signedIn, sent) => {
      oauth.props = {
        disabled: false,
        nativeSignIn: {
          signInWithGoogle: () => Promise.resolve(signedIn),
          signInWithApple: () => Promise.resolve(signedIn),
        },
      };
      const { natively, user } = show({ providers: true });

      await screen.findByRole("textbox", { name: "Your Name" });
      await user.click(method(name).getByRole("button", { name: "Link" }));

      await expect.poll(() => natively.last()).toEqual(sent);
    },
  );

  it("links nothing when the sheet is dismissed, and says when it fails", async () => {
    const signInWithGoogle = vi
      .fn<NativeSignInHandlers["signInWithGoogle"]>()
      .mockResolvedValueOnce(null)
      .mockRejectedValueOnce(new Error("No network"));
    vi.spyOn(console, "error").mockImplementation(() => {});
    oauth.props = {
      disabled: false,
      nativeSignIn: { signInWithGoogle, signInWithApple: null },
    };
    const { natively, user } = show({ providers: true });

    await screen.findByRole("textbox", { name: "Your Name" });
    const link = method("Google").getByRole("button", { name: "Link" });
    expect(method("Apple").queryByRole("button", { name: "Link" })).toBeNull();
    await user.click(link);
    await user.click(link);

    expect(
      await screen.findByText("Could not link. Please try again."),
    ).toBeTruthy();
    expect(natively.last()).toBeUndefined();
  });

  it("closes the account once asked if that is sure", async () => {
    const { posts, user } = show();

    await user.click(
      await screen.findByRole("button", { name: "Close Account" }),
    );
    expect(await screen.findByText("Are You Sure?")).toBeTruthy();
    // The dialog is in the page, not a portal, so MUI hides the rest from
    // the accessibility tree, the dialog's own ancestors included.
    const dialog = within(
      screen
        .getByText("Are You Sure?")
        .closest(".MuiDialog-root") as HTMLElement,
    );
    await user.click(
      dialog.getByRole("button", { name: "Close Account", hidden: true }),
    );

    await expect
      .poll(() => posts.last())
      .toMatchObject({ intent: "close-account" });
  });

  it("does not let an admin close their account", async () => {
    show({ user: { role: UserRole.ADMIN }, hosting: Hosting.SELF_HOSTED });

    expect(
      await screen.findByText(/admins can't close their account/),
    ).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Close Account" })).toBeNull();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error updating the account! Please try again!",
  });
});
