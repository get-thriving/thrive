import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { avatarColorOf } from "#/core/users/avatar-color";
import { UserAvatar } from "#/core/users/components/user-avatar";
import { renderWithProviders } from "#/core/testing/render";

describe("UserAvatar", () => {
  it("shows the picture of a user who has one", () => {
    renderWithProviders(
      <UserAvatar
        name="Ada Lovelace"
        avatarUrl="https://example.com/ada.png"
        size={40}
      />,
    );

    const picture = screen.getByRole("img", { name: "Ada Lovelace" });
    expect(picture.getAttribute("src")).toBe("https://example.com/ada.png");
    expect(screen.queryByText("AL")).toBeNull();
  });

  it("shows the initials of a user who has none, on their colour", () => {
    renderWithProviders(
      <UserAvatar
        id="me"
        name="Ada Lovelace"
        avatarUrl={undefined}
        size={40}
      />,
    );

    const initials = screen.getByText("AL");
    expect(initials.getAttribute("aria-label")).toBe("Ada Lovelace");
    expect(initials.id).toBe("me");
    expect(screen.queryByRole("img")).toBeNull();
    expect(getComputedStyle(initials).backgroundColor).toBe(
      avatarColorOf("Ada Lovelace"),
    );
  });
});
