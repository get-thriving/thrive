import { renderHook } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import {
  StrataColumnFocusContext,
  useStrataColumnFocused,
} from "#/core/infra/component/layout/strata-column-focus-context";

describe("useStrataColumnFocused", () => {
  it("is focused until a column says it is not", () => {
    expect(renderHook(() => useStrataColumnFocused()).result.current).toBe(
      true,
    );
    expect(
      renderHook(() => useStrataColumnFocused(), {
        wrapper: ({ children }) => (
          <StrataColumnFocusContext.Provider value={false}>
            {children}
          </StrataColumnFocusContext.Provider>
        ),
      }).result.current,
    ).toBe(false);
  });
});
