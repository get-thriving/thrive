import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { BirthYear } from "@jupiter/webapi-client";

import { BirthYearSelect } from "#/core/common/component/birth-year-select";
import { renderWithProviders } from "#/core/testing/render";

function sent(): string | null {
  return (
    document.querySelector<HTMLInputElement>("input[name='birthYear']")
      ?.value ?? null
  );
}

describe("BirthYearSelect", () => {
  it("starts at the year given, and sends the one picked", async () => {
    const { user } = renderWithProviders(
      <BirthYearSelect
        name="birthYear"
        label="Born"
        defaultValue={1985 as BirthYear}
        inputsEnabled
      />,
    );

    const field = await screen.findByRole("combobox", { name: "Born" });
    expect(field).toHaveValue("1985");
    expect(sent()).toBe("1985");
    await user.clear(field);
    await user.type(field, "1977");
    await user.click(screen.getByRole("option", { name: "1977" }));
    expect(sent()).toBe("1977");
  });

  it("starts at 1990 without a year, or with one out of range", async () => {
    renderWithProviders(
      <>
        <BirthYearSelect name="birthYear" label="Born" inputsEnabled />
        <BirthYearSelect
          name="other"
          label="Other"
          defaultValue={1800 as BirthYear}
          inputsEnabled
        />
      </>,
    );

    expect(await screen.findByRole("combobox", { name: "Born" })).toHaveValue(
      "1990",
    );
    expect(screen.getByRole("combobox", { name: "Other" })).toHaveValue("1990");
  });

  it("can be left without a year, where that is allowed", async () => {
    const { user } = renderWithProviders(
      <BirthYearSelect
        name="birthYear"
        label="Born"
        value={1985 as BirthYear}
        allowNoneBirthYear
        inputsEnabled
      />,
    );

    await user.click(await screen.findByRole("combobox", { name: "Born" }));
    await user.click(screen.getByRole("option", { name: "N/A" }));
    expect(sent()).toBe("N/A");
  });

  it("tells the year picked instead of sending it, and offers only the years let through", async () => {
    const onChange = vi.fn();
    const { user } = renderWithProviders(
      <BirthYearSelect
        name="birthYear"
        label="Born"
        value={2000 as BirthYear}
        filter={(year) => year >= 2000 && year <= 2002}
        onChange={onChange}
        inputsEnabled
      />,
    );

    await user.click(await screen.findByRole("combobox", { name: "Born" }));
    expect(
      screen.getAllByRole("option").map((option) => option.textContent),
    ).toEqual(["2000", "2001", "2002"]);
    await user.click(screen.getByRole("option", { name: "2002" }));
    expect(onChange).toHaveBeenCalledWith(2002);
    expect(sent()).toBeNull();
  });

  it("tells no year, not a made-up one, when N/A is picked", async () => {
    const onChange = vi.fn();
    const { user } = renderWithProviders(
      <BirthYearSelect
        name="birthYear"
        label="Born"
        value={1985 as BirthYear}
        allowNoneBirthYear
        onChange={onChange}
        inputsEnabled
      />,
    );

    await user.click(await screen.findByRole("combobox", { name: "Born" }));
    await user.click(screen.getByRole("option", { name: "N/A" }));
    expect(onChange).toHaveBeenCalledWith(null);
  });
});
