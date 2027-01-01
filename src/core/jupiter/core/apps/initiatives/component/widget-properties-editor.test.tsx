import { InitiativeStatus } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";

import { InitiativeWidgetPropertiesEditor } from "#/core/apps/initiatives/component/widget-properties-editor";
import { anInitiative } from "#/core/apps/initiatives/testing/initiative";
import { renderWithProviders } from "#/core/testing/render";

function show(defaultValue: string | null) {
  const onChange = vi.fn();
  const rendered = renderWithProviders(
    <InitiativeWidgetPropertiesEditor
      name="initiative"
      allInitiatives={[
        anInitiative("1", "Be calm", { status: InitiativeStatus.NOT_STARTED }),
        anInitiative("2", "Health"),
      ]}
      defaultValue={defaultValue}
      inputsEnabled
      onChange={onChange}
    />,
  );
  return { onChange, ...rendered };
}

function picked(): string {
  return document.querySelector<HTMLInputElement>("input[name='initiative']")!
    .value;
}

it("picks one, with those in progress first", async () => {
  const { user, onChange } = show(null);

  await user.click(
    await screen.findByRole("combobox", { name: "Initiative to show" }),
  );
  expect(
    (await screen.findAllByRole("option")).map((option) => option.textContent),
  ).toEqual(["Health", "Be calm"]);
  expect(screen.getByText("Not started")).toBeTruthy();
  await user.click(screen.getByRole("option", { name: "Be calm" }));

  expect(picked()).toBe("1");
  expect(onChange).toHaveBeenLastCalledWith("1");
});

it("can go back to none", async () => {
  const { user, onChange } = show("2");

  const field = await screen.findByRole("combobox", {
    name: "Initiative to show",
  });
  expect(field).toHaveValue("Health");
  await user.click(field);
  await user.click(screen.getByRole("button", { name: "Clear" }));

  expect(picked()).toBe("");
  expect(onChange).toHaveBeenLastCalledWith(null);
  expect(screen.queryByRole("alert")).toBeNull();
});

it("says when the one it showed is gone", async () => {
  show("7");

  expect(await screen.findByRole("alert")).toHaveTextContent(
    "is archived or no longer available to you",
  );
  expect(picked()).toBe("");
});
