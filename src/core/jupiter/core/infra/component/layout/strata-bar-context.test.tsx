import { renderHook } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import {
  StrataBarContext,
  useStrataBar,
} from "#/core/infra/component/layout/strata-bar-context";

describe("useStrataBar", () => {
  it("is the bar a control is in, or nothing outside one", () => {
    expect(renderHook(() => useStrataBar()).result.current).toBeNull();
    expect(
      renderHook(() => useStrataBar(), {
        wrapper: ({ children }) => (
          <StrataBarContext.Provider value={{ folded: 2, title: "Notes" }}>
            {children}
          </StrataBarContext.Provider>
        ),
      }).result.current,
    ).toEqual({ folded: 2, title: "Notes" });
  });
});
