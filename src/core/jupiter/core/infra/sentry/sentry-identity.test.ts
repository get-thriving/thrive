import * as Sentry from "@sentry/react-router";
import { afterEach, describe, expect, it } from "vitest";

import {
  clearBrowserIdentity,
  tagBrowserWithIdentity,
  tagRequestWithIdentity,
} from "#/core/infra/sentry/sentry-identity";

const IDENTITY = { userId: "7", workspaceId: "9" };

afterEach(() => {
  Sentry.getIsolationScope().setUser(null);
  Sentry.getIsolationScope().setTags({ workspace_id: undefined });
  Sentry.getIsolationScope().setAttributes({
    "user.id": undefined,
    workspace_id: undefined,
  });
});

describe("tagRequestWithIdentity", () => {
  it("names the user by id, and the workspace as a tag", () => {
    tagRequestWithIdentity(IDENTITY);

    const scope = Sentry.getIsolationScope().getScopeData();
    expect(scope.user).toEqual({ id: "7" });
    expect(scope.tags).toEqual({ workspace_id: "9" });
  });

  it("puts the same two on the log lines, which carry attributes", () => {
    tagRequestWithIdentity(IDENTITY);

    const scope = Sentry.getIsolationScope().getScopeData();
    expect(scope.attributes).toMatchObject({
      "user.id": "7",
      workspace_id: "9",
    });
  });
});

describe("tagBrowserWithIdentity", () => {
  it("names the user by id, and the workspace as a tag", () => {
    tagBrowserWithIdentity(IDENTITY);

    const scope = Sentry.getIsolationScope().getScopeData();
    expect(scope.user).toEqual({ id: "7" });
    expect(scope.tags).toEqual({ workspace_id: "9" });
  });

  it("is undone by clearing it, for a logout that does not reload", () => {
    tagBrowserWithIdentity(IDENTITY);

    clearBrowserIdentity();

    const scope = Sentry.getIsolationScope().getScopeData();
    expect(scope.user).toEqual({});
    expect(scope.tags.workspace_id).toBeUndefined();
  });
});
