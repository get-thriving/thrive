import { render } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { StreakFlame } from "#/core/gamification/component/streak-flame";

describe("StreakFlame", () => {
  it("draws each layer as its streak is", () => {
    const { container } = render(
      <StreakFlame size={20} task="lit" habit="open" />,
    );

    const [outer, core] = container.querySelectorAll("path");
    expect(outer.dataset.state).toBe("lit");
    expect(outer.getAttribute("fill")).toBe("var(--strata-teal)");
    expect(core.dataset.state).toBe("open");
    expect(core.getAttribute("stroke")).toBe("var(--strata-amber)");
  });

  it("is faint when the streak is let be", () => {
    const { container } = render(
      <StreakFlame size={20} task="off" habit="off" />,
    );

    expect(container.querySelector("path")?.getAttribute("stroke")).toBe(
      "var(--strata-line-strong)",
    );
  });
});
