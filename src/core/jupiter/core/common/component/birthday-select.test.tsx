import type { Birthday } from "@jupiter/webapi-client";
import { screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { BirthdaySelect } from "#/core/common/component/birthday-select";
import { renderWithProviders } from "#/core/testing/render";

function hiddenValue(container: HTMLElement): string | null {
  return (
    container.querySelector<HTMLInputElement>('input[name="birthday"]')
      ?.value ?? null
  );
}

describe("BirthdaySelect", () => {
  it("sends the birthday it starts with", () => {
    const { container } = renderWithProviders(
      <BirthdaySelect
        name="birthday"
        initialValue={"3 Nov" as Birthday}
        inputsEnabled
      />,
    );

    expect(hiddenValue(container)).toBe("3 Nov");
  });

  it("sends nothing while it is N/A", () => {
    const { container } = renderWithProviders(
      <BirthdaySelect name="birthday" inputsEnabled />,
    );

    expect(hiddenValue(container)).toBe("");
  });

  it("offers only the days of the month that is chosen", async () => {
    const { user } = renderWithProviders(
      <BirthdaySelect
        name="birthday"
        initialValue={"3 Feb" as Birthday}
        inputsEnabled
      />,
    );

    await user.click(screen.getByRole("combobox", { name: "Birthday Day" }));
    const days = within(screen.getByRole("listbox"));

    expect(days.getByRole("option", { name: "29th" })).toBeInTheDocument();
    expect(
      days.queryByRole("option", { name: "30th" }),
    ).not.toBeInTheDocument();
  });

  it("moves a day the new month does not have to its last day", async () => {
    const { container, user } = renderWithProviders(
      <BirthdaySelect
        name="birthday"
        initialValue={"31 Jan" as Birthday}
        inputsEnabled
      />,
    );

    await user.click(screen.getByRole("combobox", { name: "Birthday Month" }));
    await user.click(screen.getByRole("option", { name: "April" }));

    expect(hiddenValue(container)).toBe("30 Apr");
  });

  it("tells of each day picked, as the box sends it", async () => {
    const changes: string[] = [];
    const { user } = renderWithProviders(
      <BirthdaySelect
        name="birthday"
        initialValue={"31 Jan" as Birthday}
        inputsEnabled
        onChange={(birthday) => changes.push(birthday)}
      />,
    );

    await user.click(screen.getByRole("combobox", { name: "Birthday Month" }));
    await user.click(screen.getByRole("option", { name: "April" }));
    await user.click(screen.getByRole("combobox", { name: "Birthday Day" }));
    await user.click(screen.getByRole("option", { name: "N/A" }));

    expect(changes).toEqual(["30 Apr", ""]);
  });
});
