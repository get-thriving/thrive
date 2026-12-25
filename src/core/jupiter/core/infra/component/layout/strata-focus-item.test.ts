import { describe, expect, it, vi } from "vitest";

import { strataFocusItem } from "#/core/infra/component/layout/strata-focus-item";

describe("strataFocusItem", () => {
  it("focuses the item without a jump, and brings it into view", () => {
    const item = document.createElement("button");
    document.body.append(item);
    item.scrollIntoView = vi.fn();
    const focus = vi.spyOn(item, "focus");

    strataFocusItem(item);

    expect(focus).toHaveBeenCalledWith({ preventScroll: true });
    expect(item.scrollIntoView).toHaveBeenCalledWith({
      block: "nearest",
      inline: "nearest",
    });
    expect(document.activeElement).toBe(item);
    item.remove();
  });
});
