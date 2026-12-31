import { act, renderHook } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const KEY = "strata:column-sizes";

async function fresh() {
  vi.resetModules();
  return await import("#/core/infra/component/layout/strata-column-sizes");
}

describe("the sizes the user gave to columns", () => {
  beforeEach(() => {
    window.localStorage.clear();
  });

  afterEach(() => {
    window.localStorage.clear();
  });

  it("are kept in the browser, and nothing for a column as declared", async () => {
    const sizes = await fresh();
    const { result } = renderHook(() => sizes.useStrataColumnDeltas());
    expect(sizes.STRATA_COLUMN_SIZES_STORAGE_KEY).toBe(KEY);
    expect(result.current.size).toBe(0);

    act(() => sizes.strataSetColumnDelta("habits", 1));
    act(() => sizes.strataSetColumnDelta("notes", -1));
    act(() => sizes.strataSetColumnDelta("notes", 0));

    expect([...result.current]).toEqual([["habits", 1]]);
    expect(JSON.parse(window.localStorage.getItem(KEY)!)).toEqual({
      habits: 1,
    });
  });

  it("are all put back at once", async () => {
    const sizes = await fresh();
    sizes.strataSetColumnDelta("habits", 2);
    const { result } = renderHook(() => sizes.useStrataColumnDeltas());

    act(() => sizes.strataResetColumnDeltas());

    expect(result.current.size).toBe(0);
    expect(window.localStorage.getItem(KEY)).toBeNull();
  });

  it("read what is kept, leaving out what is not a size", async () => {
    window.localStorage.setItem(
      KEY,
      JSON.stringify({ a: 1, b: 0, c: 1.5, d: "2", e: -2 }),
    );
    const sizes = await fresh();

    const { result } = renderHook(() => sizes.useStrataColumnDeltas());

    expect([...result.current]).toEqual([
      ["a", 1],
      ["e", -2],
    ]);
  });

  it("read nothing from what is not JSON, and follow another tab", async () => {
    window.localStorage.setItem(KEY, "{nope");
    const sizes = await fresh();
    const { result } = renderHook(() => sizes.useStrataColumnDeltas());
    expect(result.current.size).toBe(0);

    window.localStorage.setItem(KEY, JSON.stringify({ a: 3 }));
    act(() => {
      window.dispatchEvent(new StorageEvent("storage", { key: KEY }));
    });

    expect(result.current.get("a")).toBe(3);
  });
});
