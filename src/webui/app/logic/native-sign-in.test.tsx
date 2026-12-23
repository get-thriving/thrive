import { AppPlatform, AppShell } from "@jupiter/webapi-client";
import type { ReactNode } from "react";
import { renderHook } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { ShellFeature } from "@jupiter/core/frontdoor";

import type { ServicePropertiesClient } from "~/logic/config";
import { ServicePropertiesContext } from "~/logic/config";
import {
  signInWithAppleNatively,
  signInWithGoogleNatively,
  useOAuthProviderButtonProps,
} from "~/logic/native-sign-in";

const socialLogin = vi.hoisted(() => ({
  initialize: vi.fn(),
  login: vi.fn(),
}));

vi.mock("@capgo/capacitor-social-login", () => ({ SocialLogin: socialLogin }));

const CONFIG = { googleWebClientId: "web", googleIosClientId: "ios" };

function buttonPropsIn(
  appShell: AppShell,
  appPlatform: AppPlatform,
  shellFeatures?: string[],
) {
  const properties = {
    frontDoorInfo: { appShell, appPlatform, shellFeatures },
    nativeSignIn: CONFIG,
  } as unknown as ServicePropertiesClient;
  const wrapper = ({ children }: { children: ReactNode }) => (
    <ServicePropertiesContext.Provider value={properties}>
      {children}
    </ServicePropertiesContext.Provider>
  );
  return renderHook(() => useOAuthProviderButtonProps(), { wrapper }).result
    .current;
}

describe("signing in through the app shell's own SDKs", () => {
  describe("the OAuth buttons", () => {
    it("use the redirect flow in a browser", () => {
      expect(
        buttonPropsIn(AppShell.BROWSER, AppPlatform.DESKTOP_MACOS),
      ).toEqual({ disabled: false, nativeSignIn: undefined });
    });

    it("are off in a mobile app that cannot sign in natively", () => {
      expect(
        buttonPropsIn(AppShell.MOBILE_CAPACITOR, AppPlatform.MOBILE_IOS),
      ).toEqual({ disabled: true, nativeSignIn: undefined });
    });

    it("sign in with Google and Apple natively on an iPhone or an iPad", () => {
      for (const platform of [AppPlatform.MOBILE_IOS, AppPlatform.TABLET_IOS]) {
        const props = buttonPropsIn(AppShell.MOBILE_CAPACITOR, platform, [
          ShellFeature.NATIVE_SIGN_IN,
        ]);

        expect(props.disabled).toBe(false);
        expect(props.nativeSignIn?.signInWithGoogle).toBeInstanceOf(Function);
        expect(props.nativeSignIn?.signInWithApple).toBe(
          signInWithAppleNatively,
        );
      }
    });

    it("sign in with Apple by the redirect flow on Android, which has no native one", () => {
      const props = buttonPropsIn(
        AppShell.MOBILE_CAPACITOR,
        AppPlatform.MOBILE_ANDROID,
        [ShellFeature.NATIVE_SIGN_IN],
      );

      expect(props.nativeSignIn?.signInWithApple).toBeNull();
    });
  });

  describe("with Google", () => {
    it("asks for a code the backend exchanges, with a refresh token", async () => {
      socialLogin.login.mockResolvedValue({
        result: { serverAuthCode: "code" },
      });

      expect(await signInWithGoogleNatively(CONFIG)).toEqual({
        code: "code",
        userJson: null,
      });
      expect(socialLogin.initialize).toHaveBeenCalledWith({
        google: {
          webClientId: "web",
          iOSClientId: "ios",
          iOSServerClientId: "web",
          mode: "offline",
        },
      });
      expect(socialLogin.login).toHaveBeenCalledWith({
        provider: "google",
        options: { forceRefreshToken: true },
      });
    });

    it("fails when Google gives no code", async () => {
      socialLogin.login.mockResolvedValue({ result: { idToken: "t" } });

      await expect(signInWithGoogleNatively(CONFIG)).rejects.toThrow(
        "did not return an authorisation code",
      );
    });

    it.each(["User cancelled", "12501", "The user dismissed it"])(
      "is nothing when the person backs out (%s)",
      async (message) => {
        socialLogin.login.mockRejectedValue(new Error(message));

        expect(await signInWithGoogleNatively(CONFIG)).toBeNull();
      },
    );

    it("fails on any other error", async () => {
      socialLogin.login.mockRejectedValue(new Error("network down"));

      await expect(signInWithGoogleNatively(CONFIG)).rejects.toThrow(
        "network down",
      );
    });
  });

  describe("with Apple", () => {
    it("asks for the raw code, and passes on the name Apple gives only once", async () => {
      socialLogin.login.mockResolvedValue({
        result: {
          authorizationCode: "code",
          profile: { givenName: "Ada", familyName: null },
        },
      });

      expect(await signInWithAppleNatively()).toEqual({
        code: "code",
        userJson: JSON.stringify({ name: { firstName: "Ada", lastName: "" } }),
      });
      expect(socialLogin.initialize).toHaveBeenCalledWith({
        apple: { redirectUrl: "", useProperTokenExchange: true },
      });
      expect(socialLogin.login).toHaveBeenCalledWith({
        provider: "apple",
        options: { scopes: ["name", "email"] },
      });
    });

    it("has no name to pass on after the first sign in", async () => {
      socialLogin.login.mockResolvedValue({
        result: { authorizationCode: "code", profile: {} },
      });

      expect((await signInWithAppleNatively())?.userJson).toBeNull();
    });

    it("fails when Apple gives no code", async () => {
      socialLogin.login.mockResolvedValue({
        result: { authorizationCode: "", profile: {} },
      });

      await expect(signInWithAppleNatively()).rejects.toThrow(
        "did not return an authorisation code",
      );
    });

    it("is nothing when the person backs out", async () => {
      socialLogin.login.mockRejectedValue("Error 1001");

      expect(await signInWithAppleNatively()).toBeNull();
    });
  });
});
