import { render } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { StreakDaysText } from "#/core/gamification/component/streak-days-text";

describe("StreakDaysText", () => {
  it.each([
    [0, "0 days"],
    [1, "1 day"],
    [25, "25 days"],
  ])("counts %d", (days, text) => {
    const { container } = render(<StreakDaysText days={days} size={32} />);

    expect(container.textContent).toBe(text);
  });
});
