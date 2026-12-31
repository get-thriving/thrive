import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { IsKeySelect } from "#/core/common/component/is-key-select";
import { renderWithProviders } from "#/core/testing/render";

function sent(): string | null {
  return (
    document.querySelector<HTMLInputElement>("input[name='isKey']")?.value ??
    null
  );
}

describe("IsKeySelect", () => {
  it("turns key on and off, and sends it only when on", async () => {
    const { user } = renderWithProviders(
      <IsKeySelect name="isKey" inputsEnabled />,
    );

    const key = await screen.findByRole("button", { name: "Key" });
    expect(key).toHaveAttribute("aria-pressed", "false");
    expect(sent()).toBeNull();

    await user.click(key);
    expect(key).toHaveAttribute("aria-pressed", "true");
    expect(sent()).toBe("on");
    await user.click(key);
    expect(sent()).toBeNull();
  });

  it("starts as it is given, and cannot be changed while inputs are off", async () => {
    renderWithProviders(
      <IsKeySelect name="isKey" defaultValue inputsEnabled={false} />,
    );

    expect(await screen.findByRole("button", { name: "Key" })).toBeDisabled();
    expect(sent()).toBe("on");
  });

  it("says when it is turned on or off", async () => {
    const onChange = vi.fn();
    const { user } = renderWithProviders(
      <IsKeySelect name="isKey" inputsEnabled onChange={onChange} />,
    );

    await user.click(await screen.findByRole("button", { name: "Key" }));
    await user.click(screen.getByRole("button", { name: "Key" }));

    expect(onChange.mock.calls).toEqual([[true], [false]]);
  });
});
