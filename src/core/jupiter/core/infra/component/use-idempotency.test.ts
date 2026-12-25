import { act, renderHook, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";

import { useIdempotencyKey } from "#/core/infra/component/use-idempotency";

describe("useIdempotencyKey", () => {
  afterEach(() => {
    window.sessionStorage.clear();
  });

  it("makes a key and keeps it in the session", async () => {
    const { result } = renderHook(() => useIdempotencyKey("checkout"));

    await waitFor(() => expect(result.current.key).not.toBe(""));
    expect(window.sessionStorage.getItem("checkout")).toBe(result.current.key);
  });

  it("reuses the key a reload left behind", async () => {
    window.sessionStorage.setItem("checkout", "key-from-before");

    const { result } = renderHook(() => useIdempotencyKey("checkout"));

    await waitFor(() => expect(result.current.key).toBe("key-from-before"));
  });

  it("gives different storage keys different keys", async () => {
    const first = renderHook(() => useIdempotencyKey("one"));
    const second = renderHook(() => useIdempotencyKey("two"));

    await waitFor(() => {
      expect(first.result.current.key).not.toBe("");
      expect(second.result.current.key).not.toBe("");
    });
    expect(first.result.current.key).not.toBe(second.result.current.key);
  });

  it("forgets the key once cleared, so the next attempt gets a new one", async () => {
    const { result, rerender } = renderHook(
      ({ storageKey }) => useIdempotencyKey(storageKey),
      { initialProps: { storageKey: "checkout" } },
    );
    await waitFor(() => expect(result.current.key).not.toBe(""));
    const firstKey = result.current.key;

    act(() => result.current.clear());
    expect(window.sessionStorage.getItem("checkout")).toBeNull();

    rerender({ storageKey: "checkout-again" });
    rerender({ storageKey: "checkout" });
    await waitFor(() => expect(result.current.key).not.toBe(firstKey));
  });
});
