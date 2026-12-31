import { FormControl, InputLabel } from "@mui/material";
import { screen } from "@testing-library/react";
import { useState } from "react";
import { describe, expect, it, vi } from "vitest";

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

  it("is controlled when it says where the streams picked go", async () => {
    const picked = vi.fn();
    function Controlled() {
      const [refIds, setRefIds] = useState(["1"]);
      return (
        <FormControl>
          <InputLabel id="streams">Streams</InputLabel>
          <ScheduleStreamMultiSelect
            labelId="streams"
            name="streams"
            readOnly={false}
            allScheduleStreams={STREAMS}
            defaultValue={refIds}
            onChange={(value) => {
              picked(value);
              setRefIds(value);
            }}
          />
        </FormControl>
      );
    }
    const { user } = renderWithProviders(<Controlled />);

    await user.click(await screen.findByRole("combobox", { name: "Streams" }));
    await user.click(screen.getByRole("option", { name: "Home" }));

    expect(picked).toHaveBeenCalledWith(["1", "2"]);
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
