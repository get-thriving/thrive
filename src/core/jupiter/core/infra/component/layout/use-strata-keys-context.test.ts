import { act, renderHook } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import {
  STRATA_QUIET_KEYS_CONTEXT,
  strataKeysContextFromPage,
} from "#/core/infra/component/layout/strata-keys-context-from-page";
import { useStrataKeysContext } from "#/core/infra/component/layout/use-strata-keys-context";
import type { StrataKeysContext } from "#/core/infra/strata/strata-keys-context";

vi.mock(
  "#/core/infra/component/layout/strata-keys-context-from-page",
  async (importOriginal) => ({
    ...(await importOriginal<
      typeof import("#/core/infra/component/layout/strata-keys-context-from-page")
    >()),
    strataKeysContextFromPage: vi.fn(),
  }),
);

function pageSays(overrides: Partial<StrataKeysContext>) {
  vi.mocked(strataKeysContextFromPage).mockReturnValue({
    ...STRATA_QUIET_KEYS_CONTEXT,
    ...overrides,
  });
}

describe("useStrataKeysContext", () => {
  beforeEach(() => {
    vi.useFakeTimers();
    pageSays({});
  });

  afterEach(() => {
    vi.useRealTimers();
    document.body.innerHTML = "";
  });

  it("reads the page at once, and again once it settles after a change", async () => {
    pageSays({ columns: 1 });
    const { result } = renderHook(() => useStrataKeysContext([]));
    expect(result.current.columns).toBe(1);

    pageSays({ columns: 2 });
    await act(async () => {
      document.body.append(document.createElement("div"));
      await Promise.resolve();
      vi.advanceTimersByTime(30);
    });

    expect(result.current.columns).toBe(2);
  });

  it("keeps the context it has when the page says the same", async () => {
    const { result } = renderHook(() => useStrataKeysContext([]));
    const first = result.current;

    pageSays({});
    await act(async () => {
      window.dispatchEvent(new Event("resize"));
      vi.advanceTimersByTime(30);
    });

    expect(result.current).toBe(first);
  });

  it("takes in that the column has commands now, when that is all that changed", async () => {
    const { result } = renderHook(() => useStrataKeysContext([]));

    pageSays({ commands: true });
    await act(async () => {
      window.dispatchEvent(new Event("resize"));
      vi.advanceTimersByTime(30);
    });

    expect(result.current.commands).toBe(true);
  });
});
