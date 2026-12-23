import { UserRole } from "@jupiter/webapi-client";
import { renderHook } from "@testing-library/react";
import { useContext } from "react";
import { describe, expect, it } from "vitest";

import {
  EMPTY_CONTEXT,
  TopLevelInfoContext,
} from "#/core/infra/top-level-context";

describe("TopLevelInfoContext", () => {
  it("is the empty context, of a standard user with nothing open", () => {
    const { result } = renderHook(() => useContext(TopLevelInfoContext));

    expect(result.current).toBe(EMPTY_CONTEXT);
    expect(EMPTY_CONTEXT.user.role).toBe(UserRole.STANDARD);
    expect(EMPTY_CONTEXT.workspace.feature_flags).toEqual({});
  });
});
