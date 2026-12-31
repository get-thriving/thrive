import { renderHook } from "@testing-library/react";
import type { ReactNode } from "react";
import { describe, expect, it, vi } from "vitest";

import { StrataColumnKeyContext } from "#/core/infra/component/layout/strata-column-key-context";
import {
  StrataColumnsContext,
  type StrataColumnsApi,
} from "#/core/infra/component/layout/strata-columns-context";
import { useColumnResizeEntries } from "#/core/infra/component/layout/use-column-resize-entries";
import { DEFAULT_KEY_BINDINGS } from "#/core/infra/strata/strata-key-defaults";

vi.mock("#/core/infra/component/use-strata-key-bindings", () => ({
  useStrataKeyBindings: () => DEFAULT_KEY_BINDINGS,
}));

function columns(overrides: {
  wider?: boolean;
  narrower?: boolean;
  resized?: boolean;
  phone?: boolean;
}) {
  return {
    phone: overrides.phone ?? false,
    canResizeColumn: vi.fn((_: string, by: number) =>
      by > 0 ? (overrides.wider ?? false) : (overrides.narrower ?? false),
    ),
    isColumnResized: vi.fn(() => overrides.resized ?? false),
    resizeColumn: vi.fn(),
    resetColumnSize: vi.fn(),
  };
}

function entries(api: ReturnType<typeof columns> | null, key: string | null) {
  return renderHook(() => useColumnResizeEntries("h"), {
    wrapper: ({ children }: { children: ReactNode }) => (
      <StrataColumnsContext.Provider
        value={api as unknown as StrataColumnsApi | null}
      >
        <StrataColumnKeyContext.Provider value={key}>
          {children}
        </StrataColumnKeyContext.Provider>
      </StrataColumnsContext.Provider>
    ),
  }).result.current;
}

describe("useColumnResizeEntries", () => {
  it("offers wider, narrower and back to the default", () => {
    const api = columns({ wider: true, resized: true });

    const [wider, narrower, reset] = entries(api, "m1");
    wider.onSelect();
    reset.onSelect();

    expect([wider.id, narrower.id, reset.id]).toEqual([
      "h-wider",
      "h-narrower",
      "h-default-size",
    ]);
    expect(wider.hint).toBe("i");
    expect([wider.disabled, narrower.disabled, reset.disabled]).toEqual([
      false,
      true,
      false,
    ]);
    expect(api.resizeColumn).toHaveBeenCalledWith("m1", 1);
    expect(api.resetColumnSize).toHaveBeenCalledWith("m1");
  });

  it("offers nothing where the column cannot be resized", () => {
    expect(entries(columns({}), "m1")).toEqual([]);
    expect(entries(columns({ wider: true, phone: true }), "m1")).toEqual([]);
    expect(entries(columns({ wider: true }), null)).toEqual([]);
    expect(entries(null, "m1")).toEqual([]);
  });
});
