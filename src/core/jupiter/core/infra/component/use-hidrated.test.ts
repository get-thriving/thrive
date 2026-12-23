import { renderHook } from "@testing-library/react";
import { renderToString } from "react-dom/server";
import { createElement } from "react";
import { describe, expect, it } from "vitest";

import { useHydrated } from "#/core/infra/component/use-hidrated";

function Shows() {
  return createElement("p", null, useHydrated() ? "browser" : "server");
}

describe("useHydrated", () => {
  it("is false on the server and true once in the browser", () => {
    expect(renderToString(createElement(Shows))).toContain("server");
    expect(renderHook(() => useHydrated()).result.current).toBe(true);
  });
});
