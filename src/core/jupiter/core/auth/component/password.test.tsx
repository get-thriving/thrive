import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { Password } from "#/core/auth/component/password";
import { renderWithProviders } from "#/core/testing/render";

function field(): HTMLInputElement {
  return document.querySelector<HTMLInputElement>("input[name='password']")!;
}

describe("Password", () => {
  it("hides what is typed until asked to show it", async () => {
    const { user } = renderWithProviders(
      <Password
        label="Password"
        name="password"
        autoComplete="current-password"
        inputsEnabled
      />,
    );

    await user.type(field(), "hunter2");
    expect(field().type).toBe("password");
    expect(field().getAttribute("autocomplete")).toBe("current-password");

    await user.click(
      screen.getByRole("button", { name: "display the password" }),
    );
    expect(field().type).toBe("text");
    expect(field().value).toBe("hunter2");

    await user.click(screen.getByRole("button", { name: "hide the password" }));
    expect(field().type).toBe("password");
  });

  it("takes nothing when inputs are off", async () => {
    const { user } = renderWithProviders(
      <Password label="Password" name="password" inputsEnabled={false} />,
    );

    await user.type(field(), "hunter2");

    expect(field().value).toBe("");
  });
});
