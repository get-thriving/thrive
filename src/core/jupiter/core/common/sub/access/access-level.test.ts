import type { AccessStatus } from "@jupiter/webapi-client";
import { AccessLevel } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  ALL_ACCESS_LEVELS,
  accessLevelAllows,
  accessLevelName,
  accessStatusAllowsWriterOrAbove,
  accessStatusIsOwner,
  entityOwnedByCurrentUser,
  SHARING_ACCESS_LEVELS,
} from "#/core/common/sub/access/access-level";

function status(accessLevel: AccessLevel): AccessStatus {
  return { access_level: accessLevel } as AccessStatus;
}

describe("access levels", () => {
  it("names each level", () => {
    expect(ALL_ACCESS_LEVELS.map(accessLevelName)).toEqual([
      "Reader",
      "Commenter",
      "Writer",
      "Owner",
    ]);
  });

  it("shares every level but owner", () => {
    expect(SHARING_ACCESS_LEVELS).toEqual(
      ALL_ACCESS_LEVELS.filter((level) => level !== AccessLevel.OWNER),
    );
  });

  it("lets a level do what the levels below it may", () => {
    for (const [index, level] of ALL_ACCESS_LEVELS.entries()) {
      for (const [requiredIndex, required] of ALL_ACCESS_LEVELS.entries()) {
        expect(accessLevelAllows(level, required)).toBe(index >= requiredIndex);
      }
    }
  });

  it("says whether an access may write", () => {
    expect(accessStatusAllowsWriterOrAbove(undefined)).toBe(false);
    expect(accessStatusAllowsWriterOrAbove(null)).toBe(false);
    expect(accessStatusAllowsWriterOrAbove(status(AccessLevel.COMMENTER))).toBe(
      false,
    );
    expect(accessStatusAllowsWriterOrAbove(status(AccessLevel.WRITER))).toBe(
      true,
    );
    expect(accessStatusAllowsWriterOrAbove(status(AccessLevel.OWNER))).toBe(
      true,
    );
  });

  it("says whether an access is the owner's", () => {
    expect(accessStatusIsOwner(undefined)).toBe(false);
    expect(accessStatusIsOwner(null)).toBe(false);
    expect(accessStatusIsOwner(status(AccessLevel.WRITER))).toBe(false);
    expect(accessStatusIsOwner(status(AccessLevel.OWNER))).toBe(true);
  });

  it("takes an entity with no owner given as the user's own", () => {
    expect(entityOwnedByCurrentUser(undefined, "1")).toBe(true);
    expect(entityOwnedByCurrentUser("1", "1")).toBe(true);
    expect(entityOwnedByCurrentUser("2", "1")).toBe(false);
  });
});
