import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { renderRoute } from "@jupiter/core/testing/render";
import { itExplainsLoadErrors } from "@jupiter/core/testing/route-page";
import { locationOf } from "@jupiter/core/testing/route-cases";
import { saveRecoveryToken } from "@jupiter/core/auth/recovery-token.server";

import * as page from "~/routes/app/lifecycle/util/local/show-recovery-token";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);
vi.mock("~/logic/config.server", () => ({
  SERVICE_PROPERTIES: {
    sessionCookieSecure: true,
    sessionCookieSecret: "test-secret",
  },
}));

const PATH = "/app/lifecycle/util/local/show-recovery-token";

function signedIn(workspace: unknown = { ref_id: "w" }) {
  apiClient.application.loadTopLevelInfo.mockResolvedValue({
    user: { ref_id: "ada", verified: true },
    workspace,
  } as never);
}

async function withCookie(token: string) {
  const args = loaderArgs(PATH);
  args.request.headers.set(
    "Cookie",
    (await saveRecoveryToken(token, true)).split(";")[0],
  );
  return args;
}

describe("the page that shows a recovery token", () => {
  it("shows the token the action handed it", async () => {
    signedIn();

    expect(await page.loader(await withCookie("rt-123"))).toEqual({
      recoveryToken: "rt-123",
    });
  });

  it("does not take a token from the address", async () => {
    signedIn();

    const result = await page.loader(
      loaderArgs(`${PATH}?recoveryToken=rt-123`),
    );

    expect(locationOf(result)).toBe("/app/workspace");
  });

  it("sends one without a workspace to make one first", async () => {
    signedIn(null);

    expect(locationOf(await page.loader(await withCookie("rt-123")))).toBe(
      "/app/lifecycle/init/create-workspace",
    );
  });
});

describe("the page that shows a recovery token, shown", () => {
  it("shows the token, and copies it once", async () => {
    const { user } = renderRoute(page, {
      path: PATH,
      loaderData: { recoveryToken: "rt-123" },
    });

    expect(await screen.findByText("rt-123")).toBeTruthy();
    await user.click(screen.getByRole("button", { name: "Copy" }));

    // The user events stand in a clipboard of their own.
    expect(await navigator.clipboard.readText()).toBe("rt-123");
    const copied = await screen.findByRole("button", { name: "Copied" });
    expect((copied as HTMLButtonElement).disabled).toBe(true);
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error showing your recovery token! Please try again!",
  });
});
