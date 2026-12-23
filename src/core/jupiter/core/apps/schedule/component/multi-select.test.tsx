import { FormControl, InputLabel } from "@mui/material";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ScheduleStreamMultiSelect } from "#/core/apps/schedule/component/multi-select";
import { aStream } from "#/core/apps/schedule/testing/schedule";
import { renderWithProviders } from "#/core/testing/render";

const STREAMS = [aStream("1", "Work"), aStream("2", "Home")];

function show(defaultValue: string[], readOnly = false) {
  return renderWithProviders(
    <FormControl>
      <InputLabel id="streams">Streams</InputLabel>
      <ScheduleStreamMultiSelect
        labelId="streams"
        label="Streams"
        name="streams"
        readOnly={readOnly}
        allScheduleStreams={STREAMS}
        defaultValue={defaultValue}
      />
    </FormControl>,
  );
}

function value(): string {
  return document.querySelector<HTMLInputElement>("input[name='streams']")!
    .value;
}

describe("ScheduleStreamMultiSelect", () => {
  it("picks many streams, and shows each picked", async () => {
    const { user } = show(["1"]);

    const field = await screen.findByRole("combobox", { name: "Streams" });
    expect(field.textContent).toBe("Work");
    await user.click(field);
    await user.click(screen.getByRole("option", { name: "Home" }));
    expect(value()).toBe("1,2");
  });

  it("names a stream it does not know rather than failing", async () => {
    show(["9"]);

    expect(await screen.findByText("Unknown stream")).toBeTruthy();
  });

  it("is locked when read only", async () => {
    show([], true);

    expect(
      await screen.findByRole("combobox", { name: "Streams" }),
    ).toHaveAttribute("aria-disabled", "true");
  });
});
