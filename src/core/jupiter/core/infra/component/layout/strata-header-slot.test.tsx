import { act, renderHook } from "@testing-library/react";
import { renderToString } from "react-dom/server";
import { describe, expect, it } from "vitest";

import {
  strataHeaderLeadKey,
  strataSetHeaderSlot,
  useStrataHeaderSlot,
} from "#/core/infra/component/layout/strata-header-slot";

function Shows() {
  return <p>{useStrataHeaderSlot("m1") === null ? "none" : "slot"}</p>;
}

describe("the slot in a column's header", () => {
  it("names the lead slot apart from the controls'", () => {
    expect(strataHeaderLeadKey("m1")).toBe("m1#lead");
  });

  it("is there once the header says so, and gone when it says not", () => {
    const element = document.createElement("div");
    const { result } = renderHook(() => useStrataHeaderSlot("m1"));
    expect(result.current).toBeNull();

    act(() => strataSetHeaderSlot("m1", { element, bar: { folded: 1 } }));
    expect(result.current).toEqual({ element, bar: { folded: 1 } });

    act(() => strataSetHeaderSlot("m1", null));
    expect(result.current).toBeNull();
  });

  it("is nothing for a section with no column, and on the server", () => {
    strataSetHeaderSlot("m1", {
      element: document.createElement("div"),
      bar: null,
    });

    expect(
      renderHook(() => useStrataHeaderSlot(null)).result.current,
    ).toBeNull();
    expect(renderToString(<Shows />)).toContain("none");
    strataSetHeaderSlot("m1", null);
  });
});
