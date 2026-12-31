import { afterEach, describe, expect, it, vi } from "vitest";

import {
  restoreScrollPosition,
  saveScrollPosition,
} from "#/core/infra/scroll-restoration";

function element(scrollTop: number) {
  return { scrollTop, scrollTo: vi.fn() } as unknown as HTMLElement & {
    scrollTo: ReturnType<typeof vi.fn>;
  };
}

describe("scroll restoration", () => {
  afterEach(() => {
    window.sessionStorage.clear();
  });

  it("brings a page back to where it was scrolled, at the left", () => {
    saveScrollPosition(element(240), "/app/workspace/calendar");
    const restored = element(0);

    restoreScrollPosition(restored, "/app/workspace/calendar");

    expect(restored.scrollTo).toHaveBeenCalledWith(0, 240);
  });

  it("goes to the top of a page it has not seen", () => {
    const restored = element(0);

    restoreScrollPosition(restored, "/app/workspace/other");

    expect(restored.scrollTo).toHaveBeenCalledWith(0, 0);
  });
});
