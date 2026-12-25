import type { ADate } from "@jupiter/webapi-client";
import { fireEvent, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { DateInputWithSuggestions } from "#/core/infra/component/date-input-with-suggestions";
import { renderWithProviders } from "#/core/testing/render";

function field(): HTMLInputElement {
  return document.querySelector("input[name='dueDate']")!;
}

describe("DateInputWithSuggestions", () => {
  it("takes a date typed in, or one of those suggested", async () => {
    const onChange = vi.fn();
    const { user } = renderWithProviders(
      <DateInputWithSuggestions
        name="dueDate"
        label="Due"
        inputsEnabled
        defaultValue={"2026-06-15" as ADate}
        onChange={onChange}
        suggestedDates={[
          { date: "2026-06-21" as ADate, label: "End of week" },
          { date: "2026-06-30" as ADate, label: "End of month" },
        ]}
      />,
    );

    await screen.findByRole("button", { name: "Pick a suggested date" });
    expect(field().value).toBe("2026-06-15");

    fireEvent.change(field(), { target: { value: "2026-06-17" } });
    expect(onChange).toHaveBeenLastCalledWith("2026-06-17");

    await user.click(
      screen.getByRole("button", { name: "Pick a suggested date" }),
    );
    await user.click(
      await screen.findByRole("button", { name: "End of month" }),
    );
    expect(field().value).toBe("2026-06-30");
    expect(onChange).toHaveBeenLastCalledWith("2026-06-30");
    await waitFor(() =>
      expect(screen.queryByText("Suggested Dates")).toBeNull(),
    );
  });

  it("has no suggestions to offer without any, and is locked when inputs are", async () => {
    renderWithProviders(
      <DateInputWithSuggestions
        name="dueDate"
        label="Due"
        inputsEnabled={false}
      />,
    );

    await screen.findByText((_, el) => el?.tagName === "INPUT");
    expect(field().value).toBe("");
    expect(field().disabled).toBe(true);
    expect(screen.queryByRole("button")).toBeNull();
  });

  it("follows the value it is given", async () => {
    const { findByRole } = renderWithProviders(
      <DateInputWithSuggestions
        name="dueDate"
        label="Due"
        inputsEnabled
        value={"2026-07-01" as ADate}
        suggestedDates={[{ date: "2026-07-01" as ADate, label: "Today" }]}
      />,
    );

    await findByRole("button", { name: "Pick a suggested date" });
    expect(field().value).toBe("2026-07-01");
  });
});
