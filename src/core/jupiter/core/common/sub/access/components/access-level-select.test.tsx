import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { AccessLevel } from "@jupiter/webapi-client";

import { AccessLevelSelect } from "#/core/common/sub/access/components/access-level-select";
import { renderWithProviders } from "#/core/testing/render";

function sent(): string | null {
  return (
    document.querySelector<HTMLInputElement>("input[name='level']")?.value ??
    null
  );
}

describe("AccessLevelSelect", () => {
  it("offers the levels to share at, and sends the one picked", async () => {
    const onChange = vi.fn();
    const { user } = renderWithProviders(
      <AccessLevelSelect
        name="level"
        defaultValue={AccessLevel.READER}
        inputsEnabled
        forSharing
        onChange={onChange}
      />,
    );

    expect(await screen.findByRole("button", { name: "Reader" })).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Owner" })).toBeNull();
    await user.click(screen.getByRole("button", { name: "Writer" }));
    expect(sent()).toBe(AccessLevel.WRITER);
    expect(onChange).toHaveBeenCalledWith(AccessLevel.WRITER);

    await user.click(screen.getByRole("button", { name: "Writer" }));
    expect(sent()).toBe(AccessLevel.WRITER);
  });

  it("offers every level, and sends nothing without a name", async () => {
    renderWithProviders(
      <AccessLevelSelect
        defaultValue={AccessLevel.OWNER}
        inputsEnabled={false}
        compact
      />,
    );

    expect(await screen.findByRole("button", { name: "Owner" })).toBeDisabled();
    expect(sent()).toBeNull();
  });
});
