import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { StrataMapEntry } from "#/core/infra/component/layout/strata-map-entry";
import { renderWithProviders } from "#/core/testing/render";

describe("StrataMapEntry", () => {
  it("goes to a section of a column on a click", async () => {
    const onChoose = vi.fn();
    const { user } = renderWithProviders(
      <StrataMapEntry
        label="as"
        typed={0}
        dimmed={false}
        ariaLabel="Notes, in Habits"
        section="notes"
        onChoose={onChoose}
      >
        notes
      </StrataMapEntry>,
    );

    const entry = await screen.findByRole("button", {
      name: "Notes, in Habits",
    });
    expect(entry.dataset.strataMapSection).toBe("notes");
    expect(entry.querySelector("[data-strata-map-label='as']")).not.toBeNull();
    await user.click(entry);
    expect(onChoose).toHaveBeenCalledOnce();
  });
});
