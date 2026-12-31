import { ScheduleStreamSource } from "@jupiter/webapi-client";
import { FormControl, InputLabel } from "@mui/material";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ScheduleStreamSelect } from "#/core/apps/schedule/component/select";
import { aStream } from "#/core/apps/schedule/testing/schedule";
import { renderWithProviders } from "#/core/testing/render";

const MINE = aStream("1", "Mine");
const ALSO_MINE = aStream("2", "Also mine");
const HOLIDAYS = aStream("3", "Holidays", {
  source: ScheduleStreamSource.EXTERNAL_ICAL,
});

function show(readOnly: boolean) {
  return renderWithProviders(
    <FormControl>
      <InputLabel id="stream">Stream</InputLabel>
      <ScheduleStreamSelect
        labelId="stream"
        label="Stream"
        name="stream"
        readOnly={readOnly}
        allScheduleStreams={[MINE, ALSO_MINE, HOLIDAYS]}
        defaultValue={MINE}
      />
    </FormControl>,
  );
}

function value(): string {
  return document.querySelector<HTMLInputElement>("input[name='stream']")!
    .value;
}

describe("ScheduleStreamSelect", () => {
  it("moves an event to another stream of the user's own", async () => {
    const { user } = show(false);

    const field = await screen.findByRole("combobox", { name: "Stream" });
    expect(value()).toBe("1");
    await user.click(field);
    // A stream read from an outside calendar takes no events.
    expect(screen.getByRole("option", { name: "Holidays" })).toHaveAttribute(
      "aria-disabled",
      "true",
    );
    await user.click(screen.getByRole("option", { name: "Also mine" }));
    expect(value()).toBe("2");
  });

  it("is locked when read only", async () => {
    show(true);

    expect(
      await screen.findByRole("combobox", { name: "Stream" }),
    ).toHaveAttribute("aria-disabled", "true");
  });
});
