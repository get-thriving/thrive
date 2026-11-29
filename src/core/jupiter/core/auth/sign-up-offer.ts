import { Hosting } from "@jupiter/webapi-client";

import { hasOpenSignUp } from "#/core/hosting";

export const CREATE_USER_PATH = "/app/lifecycle/init/local/create-user";
export const CREATE_FIRST_USER_PATH =
  "/app/lifecycle/init/local/create-first-user";
export const LOGIN_PATH = "/app/lifecycle/login/local/login";

/**
 * Where someone with no account goes to get one. Anyone can sign up on hosted
 * and local. A self-hosted instance has its first user and then its invites,
 * and an invite comes with its own link. So there it is the first user's page
 * while there is no user, and the login after that.
 */
export function signUpPath(hosting: Hosting, needsFirstUser: boolean): string {
  if (hasOpenSignUp(hosting)) {
    return CREATE_USER_PATH;
  }
  return needsFirstUser ? CREATE_FIRST_USER_PATH : LOGIN_PATH;
}

export interface SignUpNav {
  text: string;
  link: string;
}

/**
 * The link the login page offers to someone with no account, if there is one.
 * On hosted anyone can start a workspace. A self-hosted instance has no such
 * link, as people join through an invite, apart from the one case where there
 * is no one yet and the instance needs setting up.
 */
export function signUpNav(
  hosting: Hosting,
  needsFirstUser: boolean,
): SignUpNav | null {
  if (hasOpenSignUp(hosting)) {
    return { text: "New Workspace", link: CREATE_USER_PATH };
  }
  if (needsFirstUser) {
    return { text: "Set Up Instance", link: CREATE_FIRST_USER_PATH };
  }
  return null;
}
