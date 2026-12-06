import { Hosting } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { signUpNav, signUpPath } from "#/core/auth/sign-up-offer";
import {
  CREATE_FIRST_USER_PATH,
  CREATE_USER_PATH,
  LOGIN_PATH,
} from "#/core/infra/routes";

describe("signUpPath", () => {
  it("is the open sign-up on hosted and local, whoever is there", () => {
    for (const hosting of [Hosting.HOSTED_GLOBAL, Hosting.LOCAL]) {
      expect(signUpPath(hosting, false)).toBe(CREATE_USER_PATH);
      expect(signUpPath(hosting, true)).toBe(CREATE_USER_PATH);
    }
  });

  it("is the first user's page on a self-hosted instance with no users", () => {
    expect(signUpPath(Hosting.SELF_HOSTED, true)).toBe(CREATE_FIRST_USER_PATH);
  });

  it("is the login on a self-hosted instance with users", () => {
    expect(signUpPath(Hosting.SELF_HOSTED, false)).toBe(LOGIN_PATH);
  });
});

describe("signUpNav", () => {
  it("offers a new workspace on hosted and local", () => {
    for (const hosting of [Hosting.HOSTED_GLOBAL, Hosting.LOCAL]) {
      expect(signUpNav(hosting, false)).toEqual({
        text: "New Workspace",
        link: CREATE_USER_PATH,
      });
    }
  });

  it("offers no workspace on a self-hosted instance with users", () => {
    expect(signUpNav(Hosting.SELF_HOSTED, false)).toBeNull();
  });

  it("offers to set up a self-hosted instance with no users, not a workspace", () => {
    const nav = signUpNav(Hosting.SELF_HOSTED, true);

    expect(nav).toEqual({
      text: "Set Up Instance",
      link: CREATE_FIRST_USER_PATH,
    });
    expect(nav?.text).not.toMatch(/workspace/i);
  });
});
