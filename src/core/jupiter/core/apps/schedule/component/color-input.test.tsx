import { ScheduleStreamColor } from "@jupiter/webapi-client";
import { FormControl, InputLabel } from "@mui/material";
import { screen } from "@testing-library/react";
import { useState } from "react";
import { describe, expect, it, vi } from "vitest";

import { ScheduleStreamColorInput } from "#/core/apps/schedule/component/color-input";
import { renderWithProviders } from "#/core/testing/render";

function show(readOnly: boolean) {
  return renderWithProviders(
    <FormControl>
      <InputLabel id="color">Color</InputLabel>
      <ScheduleStreamColorInput
        labelId="color"
        label="Color"
        name="color"
        readOnly={readOnly}
        value={ScheduleStreamColor.GREEN}
      />
    </FormControl>,
  );
}

function value(): string {
  return document.querySelector<HTMLInputElement>("input[name='color']")!.value;
}

describe("ScheduleStreamColorInput", () => {
  it("picks one of every color", async () => {
    const { user } = show(false);

    const field = await screen.findByRole("combobox", { name: "Color" });
    expect(field.textContent).toBe("Green");
    await user.click(field);
    expect(screen.getAllByRole("option")).toHaveLength(
      Object.values(ScheduleStreamColor).length,
    );
    await user.click(screen.getByRole("option", { name: "Purple" }));
    expect(value()).toBe(ScheduleStreamColor.PURPLE);
  });

  it("is controlled when it says where a color picked goes", async () => {
    const picked = vi.fn();
    function Controlled() {
      const [color, setColor] = useState(ScheduleStreamColor.GREEN);
      return (
        <FormControl>
          <InputLabel id="color">Color</InputLabel>
          <ScheduleStreamColorInput
            labelId="color"
            name="color"
            readOnly={false}
            value={color}
            onChange={(value) => {
              picked(value);
              setColor(value);
            }}
          />
        </FormControl>
      );
    }
    const { user } = renderWithProviders(<Controlled />);

    await user.click(await screen.findByRole("combobox", { name: "Color" }));
    await user.click(screen.getByRole("option", { name: "Purple" }));

    expect(picked).toHaveBeenCalledWith(ScheduleStreamColor.PURPLE);
    expect(value()).toBe(ScheduleStreamColor.PURPLE);
  });

  it("is locked when read only", async () => {
    show(true);

    expect(
      await screen.findByRole("combobox", { name: "Color" }),
    ).toHaveAttribute("aria-disabled", "true");
    expect(value()).toBe(ScheduleStreamColor.GREEN);
  });
});
