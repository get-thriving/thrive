import type { LoadTopLevelInfoResult } from "@jupiter/webapi-client";
import { redirect, redirectDocument } from "react-router";
import {
  signUpNav as signUpNavFor,
  signUpPath,
  type SignUpNav as SignUpNavLink,
} from "@jupiter/core/auth/sign-up-offer";

// Both pages are for the user signed in, whom the session names.
export function emailVerificationVerifyUrl(): string {
  return "/app/lifecycle/email-verification/verify";
}

export function createWorkspaceUrl(): string {
  return "/app/lifecycle/init/create-workspace";
}

export function signUpUrl(
  result: Pick<LoadTopLevelInfoResult, "hosting" | "needs_first_user">,
): string {
  return signUpPath(result.hosting, result.needs_first_user);
}

export function signUpNav(
  result: Pick<LoadTopLevelInfoResult, "hosting" | "needs_first_user">,
): SignUpNavLink | null {
  return signUpNavFor(result.hosting, result.needs_first_user);
}

export function redirectForLifecycleState(
  result: LoadTopLevelInfoResult,
): Response {
  if (!result.user) {
    return redirect(signUpUrl(result));
  }
  if (!result.user.verified) {
    return redirect(emailVerificationVerifyUrl());
  }
  if (result.workspace) {
    return redirectDocument("/app/workspace");
  }
  return redirect(createWorkspaceUrl());
}

export function redirectForEmailVerificationPage(
  result: LoadTopLevelInfoResult,
): Response | null {
  if (!result.user) {
    return redirect(signUpUrl(result));
  }
  if (result.user.verified) {
    if (result.workspace) {
      return redirectDocument("/app/workspace");
    }
    return redirect(createWorkspaceUrl());
  }
  return null;
}
