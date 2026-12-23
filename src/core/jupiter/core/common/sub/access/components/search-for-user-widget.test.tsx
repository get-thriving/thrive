import type { UserLight } from "@jupiter/webapi-client";
import { act, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { SearchForUserWidget } from "#/core/common/sub/access/components/search-for-user-widget";
import { renderWithProviders } from "#/core/testing/render";

const ADA = {
  ref_id: "1",
  name: "Ada",
  email_address: "ada@example.com",
} as UserLight;
const BOB = {
  ref_id: "2",
  name: "Bob",
  email_address: "bob@example.com",
} as UserLight;

describe("SearchForUserWidget", () => {
  it("searches once two letters are typed, leaving out who is chosen", async () => {
    const searchUsers = vi.fn().mockResolvedValue([ADA, BOB]);
    const onChange = vi.fn();
    const { user } = renderWithProviders(
      <SearchForUserWidget
        value={[ADA]}
        onChange={onChange}
        searchUsers={searchUsers}
        inputsEnabled
      />,
    );

    const field = await screen.findByRole("combobox", { name: "Users" });
    await user.type(field, "b");
    expect(await screen.findByText("Type at least 2 characters")).toBeTruthy();
    await user.type(field, "o");
    await user.click(
      await screen.findByRole("option", { name: "Bob (bob@example.com)" }),
    );

    expect(searchUsers).toHaveBeenCalledWith("bo");
    expect(
      screen.queryByRole("option", { name: "Ada (ada@example.com)" }),
    ).toBeNull();
    expect(onChange).toHaveBeenCalledWith([ADA, BOB]);
    expect(field).toHaveValue("");
  });

  it("says when no one is found, or the search fails", async () => {
    const searchUsers = vi.fn().mockRejectedValue(new Error("down"));
    const { user } = renderWithProviders(
      <SearchForUserWidget
        value={[]}
        onChange={vi.fn()}
        searchUsers={searchUsers}
        inputsEnabled
        label="Share with"
      />,
    );

    await user.type(
      await screen.findByRole("combobox", { name: "Share with" }),
      "zed",
    );
    expect(await screen.findByText("No users found")).toBeTruthy();
  });

  it("drops the answer to a search for a query no longer there", async () => {
    let answer: (users: UserLight[]) => void = () => {};
    const searchUsers = vi.fn(
      () =>
        new Promise<UserLight[]>((resolve) => {
          answer = resolve;
        }),
    );
    const { user } = renderWithProviders(
      <SearchForUserWidget
        value={[]}
        onChange={vi.fn()}
        searchUsers={searchUsers}
        inputsEnabled
      />,
    );

    const field = await screen.findByRole("combobox", { name: "Users" });
    await user.type(field, "bo");
    await vi.waitFor(() => expect(searchUsers).toHaveBeenCalled());
    await user.type(field, "{Backspace}");
    await act(async () => answer([BOB]));

    expect(screen.getByText("Type at least 2 characters")).toBeTruthy();
    expect(screen.queryByRole("option")).toBeNull();
  });
});
