import { render } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { StreakCountUp } from "#/core/gamification/component/streak-count-up";

function part(container: HTMLElement, name: string) {
  return container.querySelector<HTMLElement>(`[data-part=${name}]`)!;
}

describe("StreakCountUp", () => {
  it("goes from the count before to the one now, and only says the latter", () => {
    const { container } = render(<StreakCountUp days={26} habit="lit" />);

    const before = part(container, "before");
    expect(before.textContent).toBe("25");
    expect(before.getAttribute("aria-hidden")).toBe("true");
    expect(part(container, "now").textContent).toBe("26");
  });

  it("lights the outer flame, and the inner one if a habit did too", () => {
    const { container } = render(<StreakCountUp days={26} habit="open" />);

    const layers = [...part(container, "lit").querySelectorAll("path")];
    expect(layers.map((layer) => layer.dataset.state)).toEqual(["lit", "open"]);
  });
});
