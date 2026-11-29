import type { LoadTopLevelInfoResult } from "@jupiter/webapi-client";
import { redirect, redirectDocument } from "react-router";
import {
  signUpNav as signUpNavFor,
  signUpPath,
  type SignUpNav as SignUpNavLink,
} from "@jupiter/core/auth/sign-up-offer";

export function emailVerificationVerifyUrl(userId: string): string {
  return `/app/lifecycle/email-verification/verify?userId=${userId}`;
}

export function createWorkspaceUrl(userId: string): string {
  return `/app/lifecycle/init/create-workspace?userId=${userId}`;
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
    return redirect(emailVerificationVerifyUrl(result.user.ref_id));
  }
  if (result.workspace) {
    return redirectDocument("/app/workspace");
  }
  return redirect(createWorkspaceUrl(result.user.ref_id));
}

export function redirectForEmailVerificationPage(
  result: LoadTopLevelInfoResult,
  userId: string,
): Response | null {
  if (!result.user) {
    return redirect(signUpUrl(result));
  }
  if (result.user.ref_id !== userId) {
    return redirectForLifecycleState(result);
  }
  if (result.user.verified) {
    if (result.workspace) {
      return redirectDocument("/app/workspace");
    }
    return redirect(createWorkspaceUrl(result.user.ref_id));
  }
  return null;
}
