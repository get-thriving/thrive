import { screen, waitFor, within } from "@testing-library/react";
import { expect, it, vi } from "vitest";

import { InitiativeDateInput } from "#/core/apps/initiatives/component/date-input";
import { renderWithProviders } from "#/core/testing/render";

function show(edge: "start" | "end" = "start", value = "2026-Q3") {
  const onChange = vi.fn();
  const rendered = renderWithProviders(
    <InitiativeDateInput
      name="startDate"
      label="Starts"
      edge={edge}
      value={value}
      inputsEnabled={true}
      onChange={onChange}
    />,
  );
  const open = async () => {
    await rendered.user.click(
      await screen.findByRole("button", { name: /^Starts:/u }),
    );
    return within(await screen.findByRole("dialog", { name: "Starts" }));
  };
  return { ...rendered, onChange, open };
}

it("posts the date, and shows it", async () => {
  show();

  expect(
    await screen.findByRole("button", { name: "Starts: Q3 2026" }),
  ).toHaveTextContent("Starts Q3 2026");
  expect(
    document.querySelector<HTMLInputElement>("input[name='startDate']")!.value,
  ).toBe("2026-Q3");
});

it("picks a month or a quarter of any year", async () => {
  const { user, onChange, open } = show();

  let picker = await open();
  expect(picker.getByRole("button", { name: "Q3 2026" })).toHaveAttribute(
    "aria-pressed",
    "true",
  );
  await user.click(picker.getByRole("button", { name: "Nov 2026" }));
  expect(onChange).toHaveBeenLastCalledWith("2026-11");
  await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());

  picker = await open();
  await user.click(picker.getByRole("button", { name: "The year after" }));
  await user.click(picker.getByRole("button", { name: "Q1 2027" }));
  expect(onChange).toHaveBeenLastCalledWith("2027-Q1");
  await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());

  // It opens at the year of the date again.
  picker = await open();
  await user.click(picker.getByRole("button", { name: "The year before" }));
  await user.click(picker.getByRole("button", { name: "Jan 2025" }));
  expect(onChange).toHaveBeenLastCalledWith("2025-01");
});

it("changes nothing when it is closed", async () => {
  const { user, onChange, open } = show();

  await open();
  await user.keyboard("{Escape}");

  await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
  expect(onChange).not.toHaveBeenCalled();
});

it.each([
  ["start", "It starts on the first day, now 1 Jul 2026."],
  ["end", "It ends on the last day, now 30 Sep 2026."],
] as const)("says which day the %s stands for", async (edge, text) => {
  const { open } = show(edge);

  expect((await open()).getByText(text, { exact: false })).toBeTruthy();
});
