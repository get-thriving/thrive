import { screen } from "@testing-library/react";
import { useState } from "react";
import { describe, expect, it, vi } from "vitest";
import type { Timezone } from "@jupiter/webapi-client";

import { AdditionalTimezonesSelect } from "#/core/common/component/additional-timezones-select";
import { renderWithProviders } from "#/core/testing/render";

function Picker(props: { onChange: (value: Array<Timezone>) => void }) {
  const [value, setValue] = useState(["Asia/Tokyo" as Timezone]);
  return (
    <AdditionalTimezonesSelect
      id="timezones"
      label="Other time zones"
      value={value}
      onChange={(next) => {
        setValue(next);
        props.onChange(next);
      }}
      maxTimezones={2}
      inputsEnabled
    />
  );
}

describe("AdditionalTimezonesSelect", () => {
  it("hands on the time zones chosen, up to as many as are allowed", async () => {
    const onChange = vi.fn();
    const { user } = renderWithProviders(<Picker onChange={onChange} />);

    const field = await screen.findByRole("combobox", {
      name: "Other time zones",
    });
    await user.type(field, "Europe/Buch");
    await user.click(screen.getByRole("option", { name: "Europe/Bucharest" }));
    expect(onChange).toHaveBeenLastCalledWith([
      "Asia/Tokyo",
      "Europe/Bucharest",
    ]);

    // Full: nothing more can be added.
    await user.type(field, "Europe/Lis");
    expect(
      screen.getByRole("option", { name: "Europe/Lisbon" }),
    ).toHaveAttribute("aria-disabled", "true");
  });
});
