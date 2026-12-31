import { JupiterAuthProvider } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import type { ReactNode } from "react";
import { useContext } from "react";
import { afterEach, describe, expect, it, vi } from "vitest";

import type { NativeSignInHandlers } from "#/core/auth/component/lifecycle-oauth-provider-buttons";
import { LifecycleOAuthProviderButtons } from "#/core/auth/component/lifecycle-oauth-provider-buttons";
import { GlobalPropertiesContext } from "#/core/config-client";
import { renderWithProviders } from "#/core/testing/render";

function WithAuth(props: {
  authProvider: JupiterAuthProvider;
  children: ReactNode;
}) {
  const defaults = useContext(GlobalPropertiesContext);
  return (
    <GlobalPropertiesContext.Provider
      value={{ ...defaults, authProvider: props.authProvider }}
    >
      {props.children}
    </GlobalPropertiesContext.Provider>
  );
}

// Where the sign in posts land, with what they were sent.
const posted: Array<{ path: string; form: Record<string, string> }> = [];

function landing(path: string) {
  return {
    path,
    action: async ({ request }: { request: Request }) => {
      const form = Object.fromEntries(
        (await request.formData()).entries(),
      ) as Record<string, string>;
      posted.push({ path, form });
      return null;
    },
    Component: () => <p>Landed</p>,
  };
}

function show(
  props: Parameters<typeof LifecycleOAuthProviderButtons>[0] = {},
  authProvider = JupiterAuthProvider.LOCAL_GOOGLE_APPLE,
) {
  return renderWithProviders(
    <WithAuth authProvider={authProvider}>
      <LifecycleOAuthProviderButtons {...props} />
    </WithAuth>,
    {
      path: "/app/lifecycle/login",
      routes: [
        landing("/app/lifecycle/init/google/native"),
        landing("/app/lifecycle/init/apple/native"),
      ],
    },
  );
}

afterEach(() => {
  posted.length = 0;
  vi.restoreAllMocks();
});

describe("LifecycleOAuthProviderButtons", () => {
  it("offers nothing where only passwords sign in", () => {
    const { container } = show({}, JupiterAuthProvider.LOCAL);

    expect(container.textContent).toBe("");
  });

  it("links to the redirect flows, with where to come back to", () => {
    show({ returnTo: "/app/mcp/authorize?client_id=c&state=s" });

    expect(
      screen.getByRole("link", { name: "Google" }).getAttribute("href"),
    ).toBe(
      "/app/lifecycle/init/google/prepare?returnTo=%2Fapp%2Fmcp%2Fauthorize%3Fclient_id%3Dc%26state%3Ds",
    );
    expect(
      screen.getByRole("link", { name: "Apple" }).getAttribute("href"),
    ).toBe(
      "/app/lifecycle/init/apple/prepare?returnTo=%2Fapp%2Fmcp%2Fauthorize%3Fclient_id%3Dc%26state%3Ds",
    );
  });

  it("links to the redirect flows with nothing to come back to", () => {
    show();

    expect(
      screen.getByRole("link", { name: "Google" }).getAttribute("href"),
    ).toBe("/app/lifecycle/init/google/prepare");
  });

  it("signs in through the app's own Google sheet, and posts its code", async () => {
    const nativeSignIn: NativeSignInHandlers = {
      signInWithGoogle: vi
        .fn()
        .mockResolvedValue({ code: "g-code", userJson: null }),
      signInWithApple: null,
    };
    const { user } = show({ nativeSignIn });

    // An app with no Apple sign in offers none.
    expect(screen.queryByRole("button", { name: "Apple" })).toBeNull();
    await user.click(screen.getByRole("button", { name: "Google" }));

    expect(await screen.findByText("Landed")).toBeTruthy();
    expect(posted).toEqual([
      { path: "/app/lifecycle/init/google/native", form: { code: "g-code" } },
    ]);
  });

  it("posts the name Apple sends on the first sign in", async () => {
    const nativeSignIn: NativeSignInHandlers = {
      signInWithGoogle: vi.fn(),
      signInWithApple: vi.fn().mockResolvedValue({
        code: "a-code",
        userJson: '{"name":{"firstName":"Ada"}}',
      }),
    };
    const { user } = show({ nativeSignIn });

    await user.click(screen.getByRole("button", { name: "Apple" }));

    expect(await screen.findByText("Landed")).toBeTruthy();
    expect(posted).toEqual([
      {
        path: "/app/lifecycle/init/apple/native",
        form: { code: "a-code", user: '{"name":{"firstName":"Ada"}}' },
      },
    ]);
  });

  it("posts nothing when the sheet is dismissed", async () => {
    const nativeSignIn: NativeSignInHandlers = {
      signInWithGoogle: vi.fn().mockResolvedValue(null),
      signInWithApple: vi.fn().mockResolvedValue(null),
    };
    const { user } = show({ nativeSignIn });

    await user.click(screen.getByRole("button", { name: "Google" }));
    await user.click(screen.getByRole("button", { name: "Apple" }));

    expect(nativeSignIn.signInWithApple).toHaveBeenCalled();
    expect(posted).toEqual([]);
    expect(screen.queryByRole("alert")).toBeNull();
  });

  it("says so when the sign in fails, and clears it on another try", async () => {
    vi.spyOn(console, "error").mockImplementation(() => {});
    const signInWithGoogle = vi
      .fn()
      .mockRejectedValueOnce(new Error("bad client id"))
      .mockResolvedValueOnce(null);
    const { user } = show({
      nativeSignIn: { signInWithGoogle, signInWithApple: null },
    });

    await user.click(screen.getByRole("button", { name: "Google" }));
    expect((await screen.findByRole("alert")).textContent).toBe(
      "Could not sign in. Please try again.",
    );

    await user.click(screen.getByRole("button", { name: "Google" }));
    expect(screen.queryByRole("alert")).toBeNull();
  });

  it("can be turned off", () => {
    show({
      disabled: true,
      nativeSignIn: { signInWithGoogle: vi.fn(), signInWithApple: null },
    });

    expect(screen.getByRole("button", { name: "Google" })).toBeDisabled();
  });
});
