import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { Timezone } from "@jupiter/webapi-client";

import { AdditionalTimezonesSelect } from "#/core/common/component/additional-timezones-select";
import { renderWithProviders } from "#/core/testing/render";

function sent(): string {
  return document.querySelector<HTMLInputElement>("input[name='timezones']")!
    .value;
}

describe("AdditionalTimezonesSelect", () => {
  it("sends the time zones chosen, up to as many as are allowed", async () => {
    const { user } = renderWithProviders(
      <AdditionalTimezonesSelect
        id="timezones"
        name="timezones"
        label="Other time zones"
        initialValues={["Asia/Tokyo" as Timezone]}
        maxTimezones={2}
        inputsEnabled
      />,
    );

    expect(sent()).toBe("Asia/Tokyo");
    const field = await screen.findByRole("combobox", {
      name: "Other time zones",
    });
    await user.type(field, "Europe/Buch");
    await user.click(screen.getByRole("option", { name: "Europe/Bucharest" }));
    expect(sent()).toBe("Asia/Tokyo,Europe/Bucharest");

    // Full: nothing more can be added.
    await user.type(field, "Europe/Lis");
    expect(
      screen.getByRole("option", { name: "Europe/Lisbon" }),
    ).toHaveAttribute("aria-disabled", "true");
  });
});
