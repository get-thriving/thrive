import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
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
  untilSettled,
} from "@jupiter/core/testing/route-page";
import { expectPost, locationOf } from "@jupiter/core/testing/route-cases";

import * as page from "~/routes/app/lifecycle/email-verification/verify";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/lifecycle/email-verification/verify";

describe("verifying the email", () => {
  it("shows the address the code was sent to", async () => {
    apiClient.application.loadTopLevelInfo.mockResolvedValue({
      user: { verified: false, email_address: "ada@example.com" },
    } as never);

    expect(await page.loader(loaderArgs(PATH))).toEqual({
      emailAddress: "ada@example.com",
    });
  });

  it("sends one already verified on", async () => {
    apiClient.application.loadTopLevelInfo.mockResolvedValue({
      user: { verified: true },
      workspace: { ref_id: "w" },
    } as never);

    expect(locationOf(await page.loader(loaderArgs(PATH)))).toBe(
      "/app/workspace",
    );
  });

  it("sends a new code", async () => {
    apiClient.auth.createEmailVerificationAttempt.mockResolvedValue(
      {} as never,
    );

    expect(await page.action(actionArgs(PATH, { intent: "resend" }))).toEqual({
      theType: "no-error-some-data",
      data: { codeResent: true },
    });
  });

  it("verifies the email and goes to make a workspace", async () => {
    await expectPost(page.action, {
      path: PATH,
      form: { intent: "verify", code: "123456" },
      calls: "auth.verifyEmailVerificationAttempt",
      with: { code: "123456" },
      returns: { verified: true, can_retry: false },
      to: "/app/lifecycle/init/create-workspace",
    });
  });

  it("says the code was wrong", async () => {
    apiClient.auth.verifyEmailVerificationAttempt.mockResolvedValue({
      verified: false,
      can_retry: false,
    } as never);

    expect(
      await page.action(actionArgs(PATH, { intent: "verify", code: "1" })),
    ).toEqual({
      theType: "some-error-no-data",
      globalError: "The verification code was incorrect.",
      fieldErrors: {},
    });
  });

  it("asks for a new code once the tries have run out", async () => {
    apiClient.auth.verifyEmailVerificationAttempt.mockResolvedValue({
      verified: false,
      can_retry: true,
    } as never);

    expect(
      await page.action(actionArgs(PATH, { intent: "verify", code: "1" })),
    ).toMatchObject({
      globalError: expect.stringContaining("Please request a new code"),
      exhaustedCodeRetries: true,
    });
  });

  it("says when codes are asked for too often", async () => {
    apiClient.auth.createEmailVerificationAttempt.mockRejectedValue(
      makeApiError(429, validationErrorBody(null, "Wait a minute")),
    );

    expect(
      await page.action(actionArgs(PATH, { intent: "resend" })),
    ).toMatchObject({
      theType: "some-error-no-data",
      resendRateLimited: true,
    });
  });

  it.each([
    [502, "The email could not be sent"],
    [422, "No code is waiting"],
  ])("shows what the WebAPI said with a %s", async (status, msg) => {
    apiClient.auth.createEmailVerificationAttempt.mockRejectedValue(
      makeApiError(status, validationErrorBody(null, msg)),
    );

    expect(
      await page.action(actionArgs(PATH, { intent: "resend" })),
    ).toMatchObject({
      theType: "some-error-no-data",
      globalError: expect.stringContaining(msg),
    });
  });
});

describe("verifying the email, shown", () => {
  function disabled(element: HTMLElement) {
    return (element as HTMLInputElement | HTMLButtonElement).disabled;
  }

  function show(answer: object = { theType: "no-error-no-data" }) {
    const posts = recordPosts(answer);
    const rendered = renderRoute(page, {
      path: PATH,
      loaderData: { emailAddress: "ada@example.com" },
      action: posts.action,
    });
    return { posts, ...rendered };
  }

  it("asks for the code sent to the address, and posts it", async () => {
    const { posts, user } = show();

    expect(await screen.findByText("ada@example.com")).toBeTruthy();
    await user.type(screen.getByLabelText("Verification Code"), "123456");
    await user.click(screen.getByRole("button", { name: "Verify" }));

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "verify", code: "123456" });
  });

  it("says a new code is on its way", async () => {
    const { user } = show({
      theType: "no-error-some-data",
      data: { codeResent: true },
    });

    await user.click(
      await screen.findByRole("button", { name: "Resend Code" }),
    );

    expect(
      await screen.findByText(
        "A new verification code has been sent to your email.",
      ),
    ).toBeTruthy();
  });

  it("stops taking the code once it has expired, and offers a new one", async () => {
    const { user } = show({
      theType: "some-error-no-data",
      globalError: "Please request a new code.",
      fieldErrors: {},
      exhaustedCodeRetries: true,
    });

    await user.click(await screen.findByRole("button", { name: "Verify" }));
    await screen.findByText("Please request a new code.");
    await untilSettled();

    expect(disabled(screen.getByLabelText("Verification Code"))).toBe(true);
    expect(disabled(screen.getByRole("button", { name: "Verify" }))).toBe(true);
    expect(disabled(screen.getByRole("button", { name: "Resend Code" }))).toBe(
      false,
    );
  });

  it("stops offering a new code while too many have been asked for", async () => {
    const { user } = show({
      theType: "some-error-no-data",
      globalError: "Too many codes.",
      fieldErrors: {},
      resendRateLimited: true,
    });

    await user.click(
      await screen.findByRole("button", { name: "Resend Code" }),
    );
    await screen.findByText("Too many codes.");
    await untilSettled();

    expect(disabled(screen.getByRole("button", { name: "Resend Code" }))).toBe(
      true,
    );
    expect(disabled(screen.getByLabelText("Verification Code"))).toBe(false);
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error verifying your email! Please try again!",
  });
});
