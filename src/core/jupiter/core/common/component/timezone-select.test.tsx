import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { TimezoneSelect } from "#/core/common/component/timezone-select";
import { renderWithProviders } from "#/core/testing/render";

function sent(): string {
  return document.querySelector<HTMLInputElement>("input[name='timezone']")!
    .value;
}

describe("TimezoneSelect", () => {
  it("keeps the time zone already chosen", async () => {
    renderWithProviders(
      <TimezoneSelect
        id="timezone"
        name="timezone"
        initialValue="Asia/Tokyo"
        inputsEnabled
      />,
    );

    await screen.findByRole("combobox", { name: "Your Timezone" });
    expect(sent()).toBe("Asia/Tokyo");
  });

  it("guesses the browser's for someone who has none", async () => {
    renderWithProviders(
      <TimezoneSelect id="timezone" name="timezone" inputsEnabled />,
    );

    await screen.findByRole("combobox", { name: "Your Timezone" });
    expect(sent()).toBe(Intl.DateTimeFormat().resolvedOptions().timeZone);
  });

  it("changes to the one picked", async () => {
    const { user } = renderWithProviders(
      <TimezoneSelect
        id="timezone"
        name="timezone"
        initialValue="Asia/Tokyo"
        inputsEnabled
      />,
    );

    const field = await screen.findByRole("combobox", {
      name: "Your Timezone",
    });
    await user.clear(field);
    await user.type(field, "Europe/Buch");
    await user.click(screen.getByRole("option", { name: "Europe/Bucharest" }));
    expect(sent()).toBe("Europe/Bucharest");
  });
});
