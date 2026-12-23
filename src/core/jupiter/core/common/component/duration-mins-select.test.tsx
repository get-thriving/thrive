import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { DurationMinsSelect } from "#/core/common/component/duration-mins-select";
import { renderWithProviders } from "#/core/testing/render";

describe("DurationMinsSelect", () => {
  it("picks a common duration, or one typed in", async () => {
    const onChange = vi.fn();
    const { user } = renderWithProviders(
      <DurationMinsSelect
        name="durationMins"
        inputsEnabled
        value={30}
        onChange={onChange}
      />,
    );

    const thirty = await screen.findByRole("button", { name: "30m" });
    expect(thirty.className).toContain("contained");
    await user.click(screen.getByRole("button", { name: "60m" }));
    expect(onChange).toHaveBeenLastCalledWith(60);

    const field = screen.getByRole("spinbutton", { name: "Duration (Mins)" });
    await user.type(field, "5");
    expect(onChange).toHaveBeenLastCalledWith(305);
  });

  it("says there is none when the field is emptied", async () => {
    const onChange = vi.fn();
    const { user } = renderWithProviders(
      <DurationMinsSelect
        name="durationMins"
        inputsEnabled
        value={7}
        onChange={onChange}
      />,
    );

    await user.clear(
      await screen.findByRole("spinbutton", { name: "Duration (Mins)" }),
    );
    expect(onChange).toHaveBeenLastCalledWith(null);
  });
});
