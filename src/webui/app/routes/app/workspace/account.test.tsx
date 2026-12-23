// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import { expectPost, locationOf } from "@jupiter/core/testing/route-cases";
import {
  ColorScheme,
  KeyboardAction,
  UserAuthMethod,
  UserFeature,
} from "@jupiter/webapi-client";

import { action, loader } from "~/routes/app/workspace/account";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/account";
const RELOAD = "/app/workspace/account?invalidateTopLevel=true";
const KEEP = { should_change: false };

describe("the account page's loader", () => {
  it("loads the user, their picture and how the app looks for them", async () => {
    apiClient.users.userLoad.mockResolvedValue({
      user: { ref_id: "ada" },
      user_avatar_url: "/images/a",
    } as never);
    apiClient.users.webUiSettingsLoad.mockResolvedValue({
      web_ui_settings: { color_scheme: ColorScheme.DARK },
    } as never);

    expect(await loader(loaderArgs(PATH))).toEqual({
      user: { ref_id: "ada" },
      avatarUrl: "/images/a",
      webUiSettings: { color_scheme: ColorScheme.DARK },
    });
  });
});

describe("the account page's action", () => {
  it("saves the name and the time zone", async () => {
    await expectPost(action, {
      path: PATH,
      form: { intent: "update", name: "Ada", timezone: "Europe/Bucharest" },
      calls: "users.userUpdate",
      with: {
        name: { should_change: true, value: "Ada" },
        timezone: { should_change: true, value: "Europe/Bucharest" },
      },
      to: RELOAD,
    });
  });

  it.each([
    [[UserFeature.GAMIFICATION], [UserFeature.GAMIFICATION]],
    [[], []],
  ])("turns on the features %j", async (flags, wire) => {
    await expectPost(action, {
      path: PATH,
      form: { intent: "change-feature-flags", featureFlags: flags },
      calls: "users.userChangeFeatureFlags",
      with: { feature_flags: wire },
      to: RELOAD,
    });
  });

  it("changes how the app looks and reloads the whole page", async () => {
    await expectPost(action, {
      path: PATH,
      form: {
        intent: "update-appearance",
        colorScheme: ColorScheme.DARK,
        useExpandedRail: "on",
      },
      calls: "users.webUiSettingsUpdate",
      with: {
        color_scheme: { should_change: true, value: ColorScheme.DARK },
        use_expanded_rail: { should_change: true, value: true },
        key_bindings: KEEP,
      },
      to: PATH,
    });
  });

  it("keeps the rail open or shut without leaving the page", async () => {
    const result = await expectPost(action, {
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
    await expectPost(action, {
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
      action(
        actionArgs(PATH, { intent: "set-key-bindings", keyBindings: "[1]" }),
      ),
    ).rejects.toBeDefined();
    expect(apiClient.users.webUiSettingsUpdate).not.toHaveBeenCalled();
  });

  it("puts every key binding back", async () => {
    await expectPost(action, {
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

    await expectPost(action, {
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

    const result = await action({ ...args, request });

    expect(apiClient.users.userAvatarUpload).toHaveBeenCalledWith({
      image_base64: "AQID",
    });
    expect(locationOf(result)).toBe(RELOAD);
  });

  it("refuses an upload with no picture", async () => {
    await expect(
      action(
        actionArgs(PATH, { intent: "upload-avatar", picture: "not a file" }),
      ),
    ).rejects.toMatchObject({ status: 400 });
  });

  it("takes the picture off", async () => {
    await expectPost(action, {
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
    await expectPost(action, {
      path: PATH,
      form: { intent },
      calls: "application.unlinkAuthMethod",
      with: { auth_method: method },
      to: RELOAD,
    });
  });

  it("closes the account and leaves the app", async () => {
    await expectPost(action, {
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
      await action(actionArgs(PATH, { intent: "unlink-local" })),
    ).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
