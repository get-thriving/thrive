import { describe, expect, it } from "vitest";

import { StrataEmptySlot } from "#/core/infra/component/layout/strata-empty-slot";
import { renderWithProviders } from "#/core/testing/render";

describe("StrataEmptySlot", () => {
  it("fills the room no column took, out of the way of readers", async () => {
    renderWithProviders(<StrataEmptySlot side="left" left={64} width={120} />);

    const slot = await new Promise<HTMLElement>((resolve) => {
      const look = () => {
        const it = document.getElementById("strata-empty-slot-left");
        if (it === null) setTimeout(look, 5);
        else resolve(it);
      };
      look();
    });
    expect(slot.getAttribute("aria-hidden")).toBe("true");
    expect(slot.dataset.side).toBe("left");
    expect(slot.style.left).toBe("64px");
    expect(slot.style.width).toBe("120px");
  });
});
