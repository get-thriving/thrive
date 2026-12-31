import { describe, expect, it } from "vitest";

import {
  extractBranchFromPath,
  extractTrunkFromPath,
  isWorkspacePath,
  SELF_HOSTED_STORE_MANAGE_PATH,
  SELF_HOSTED_STORE_PATH,
  WORKSPACE_ROUTE_MATCHER,
} from "#/core/infra/routes";

describe("routes", () => {
  it("keeps the store's pages under the public store", () => {
    expect(SELF_HOSTED_STORE_MANAGE_PATH).toBe(
      `${SELF_HOSTED_STORE_PATH}/manage`,
    );
    expect(SELF_HOSTED_STORE_PATH.startsWith("/app/public/")).toBe(true);
  });

  it("knows the workspace's pages", () => {
    expect(isWorkspacePath("/app/workspace")).toBe(true);
    expect(isWorkspacePath("/app/workspace/apps/todos")).toBe(true);
    expect(isWorkspacePath("/app/workspaces")).toBe(false);
    expect(isWorkspacePath("/app/lifecycle/login")).toBe(false);
    expect(WORKSPACE_ROUTE_MATCHER.test("/app/workspace/apps")).toBe(true);
  });

  it("finds the trunk of a path", () => {
    expect(extractTrunkFromPath("/app/workspace/apps/todos/1")).toBe(
      "/app/workspace/apps",
    );
    expect(extractTrunkFromPath("/app/workspace")).toBe("/app/workspace");
    expect(extractTrunkFromPath("/app/lifecycle")).toBeNull();
  });

  it("finds the branch of a path", () => {
    expect(extractBranchFromPath("/app/workspace/apps/todos/1")).toBe(
      "/app/workspace/apps/todos",
    );
    expect(extractBranchFromPath("/app/workspace/calendar")).toBe(
      "/app/workspace/calendar",
    );
    expect(extractBranchFromPath("/app/lifecycle")).toBeNull();
  });
});
