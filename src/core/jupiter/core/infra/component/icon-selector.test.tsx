import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { IconSelector } from "#/core/infra/component/icon-selector";
import { renderWithProviders } from "#/core/testing/render";

vi.mock("emoji-picker-react", () => ({
  default: (props: { onEmojiClick: (data: { emoji: string }) => void }) => (
    <button onClick={() => props.onEmojiClick({ emoji: "🏃" })}>pick</button>
  ),
  EmojiStyle: { NATIVE: "native" },
}));

function iconField(): HTMLInputElement {
  return document.querySelector("input[name='icon']")!;
}

describe("IconSelector", () => {
  it("chooses an icon from the picker, and clears it", async () => {
    const { user } = renderWithProviders(
      <IconSelector defaultIcon="🧘" readOnly={false} />,
    );

    await screen.findByRole("button", { name: "Choose" });
    expect(iconField().value).toBe("🧘");

    await user.click(screen.getByRole("button", { name: "Choose" }));
    await user.click(await screen.findByRole("button", { name: "pick" }));
    expect(iconField().value).toBe("🏃");
    expect(screen.queryByRole("button", { name: "pick" })).toBeNull();

    await user.click(screen.getByRole("button", { name: "Clear" }));
    expect(iconField().value).toBe("");
  });

  it("changes nothing where it is read only", async () => {
    renderWithProviders(<IconSelector defaultIcon="🧘" readOnly />);

    expect(
      (await screen.findByRole("button", { name: "Choose" })).hasAttribute(
        "disabled",
      ),
    ).toBe(true);
    expect(
      screen.getByRole("button", { name: "Clear" }).hasAttribute("disabled"),
    ).toBe(true);
  });

  it("tells of each change", async () => {
    const changes: string[] = [];
    const { user } = renderWithProviders(
      <IconSelector
        defaultIcon="🧘"
        readOnly={false}
        onChange={(icon) => changes.push(icon)}
      />,
    );

    await user.click(await screen.findByRole("button", { name: "Choose" }));
    await user.click(await screen.findByRole("button", { name: "pick" }));
    await user.click(screen.getByRole("button", { name: "Clear" }));

    expect(changes).toEqual(["🏃", ""]);
  });
});
