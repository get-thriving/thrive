import { act, renderHook } from "@testing-library/react";
import type { FocusEvent, MouseEvent, TouchEvent } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import {
  PREFETCH_DWELL_MS,
  useDelayedPrefetch,
} from "#/core/infra/component/use-delayed-prefetch";

const mouse = {} as MouseEvent;
const focus = {} as FocusEvent;
const touch = {} as TouchEvent;

describe("useDelayedPrefetch", () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("passes anything other than intent through", () => {
    const { result } = renderHook(() => useDelayedPrefetch("render"));

    expect(result.current).toEqual({ prefetch: "render", handlers: {} });
  });

  it("loads once the pointer has stayed on the link, and not when it passes", () => {
    const { result } = renderHook(() => useDelayedPrefetch("intent"));
    expect(result.current.prefetch).toBe("none");

    act(() => result.current.handlers.onMouseEnter!(mouse));
    act(() => vi.advanceTimersByTime(PREFETCH_DWELL_MS - 1));
    act(() => result.current.handlers.onMouseLeave!(mouse));
    act(() => vi.advanceTimersByTime(PREFETCH_DWELL_MS));
    expect(result.current.prefetch).toBe("none");

    act(() => result.current.handlers.onFocus!(focus));
    act(() => vi.advanceTimersByTime(PREFETCH_DWELL_MS));
    expect(result.current.prefetch).toBe("render");

    act(() => result.current.handlers.onBlur!(focus));
    expect(result.current.prefetch).toBe("none");
  });

  it("loads at once for a tap", () => {
    const { result } = renderHook(() => useDelayedPrefetch("intent", 1000));

    act(() => result.current.handlers.onTouchStart!(touch));

    expect(result.current.prefetch).toBe("render");
  });
});
