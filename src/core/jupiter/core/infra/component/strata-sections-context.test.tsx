import { renderHook } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import {
  StrataSectionsContext,
  type StrataSectionsContextValue,
  useStrataSections,
} from "#/core/infra/component/strata-sections-context";

describe("useStrataSections", () => {
  it("is the stack a section is in, or nothing for one on its own", () => {
    const stack = { panelId: "leaf" } as StrataSectionsContextValue;

    expect(renderHook(() => useStrataSections()).result.current).toBeNull();
    expect(
      renderHook(() => useStrataSections(), {
        wrapper: ({ children }) => (
          <StrataSectionsContext.Provider value={stack}>
            {children}
          </StrataSectionsContext.Provider>
        ),
      }).result.current,
    ).toBe(stack);
  });
});
