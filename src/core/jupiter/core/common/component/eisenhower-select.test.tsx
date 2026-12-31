import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { Eisen } from "@jupiter/webapi-client";

import { EisenhowerSelect } from "#/core/common/component/eisenhower-select";
import { renderWithProviders } from "#/core/testing/render";

function sent(): string {
  return document.querySelector<HTMLInputElement>("input[name='eisen']")!.value;
}

describe("EisenhowerSelect", () => {
  it("sends the priority picked, and never none", async () => {
    const { user } = renderWithProviders(
      <EisenhowerSelect
        name="eisen"
        defaultValue={Eisen.REGULAR}
        inputsEnabled
      />,
    );

    await user.click(await screen.findByRole("button", { name: "Urgent" }));
    expect(sent()).toBe(Eisen.URGENT);
    await user.click(screen.getByRole("button", { name: "Urgent" }));
    expect(sent()).toBe(Eisen.URGENT);
  });

  it("cannot be changed while inputs are off", async () => {
    renderWithProviders(
      <EisenhowerSelect
        name="eisen"
        defaultValue={Eisen.IMPORTANT}
        inputsEnabled={false}
      />,
    );

    expect(
      await screen.findByRole("button", { name: "Important" }),
    ).toBeDisabled();
    expect(sent()).toBe(Eisen.IMPORTANT);
  });

  it("says what is picked, for an editor that saves as it goes", async () => {
    const onChange = vi.fn();
    const { user } = renderWithProviders(
      <EisenhowerSelect
        name="eisen"
        defaultValue={Eisen.REGULAR}
        inputsEnabled
        onChange={onChange}
      />,
    );

    await user.click(document.getElementById("eisen-urgent")!);

    expect(onChange).toHaveBeenCalledWith(Eisen.URGENT);
    expect(sent()).toBe(Eisen.URGENT);
  });
});
