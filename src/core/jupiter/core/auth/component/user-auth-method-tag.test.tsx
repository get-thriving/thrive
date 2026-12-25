import { UserAuthMethod } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { UserAuthMethodTag } from "#/core/auth/component/user-auth-method-tag";
import { renderWithProviders } from "#/core/testing/render";

describe("UserAuthMethodTag", () => {
  it.each([
    [UserAuthMethod.LOCAL, "Local"],
    [UserAuthMethod.GOOGLE, "Google"],
    [UserAuthMethod.APPLE, "Apple"],
  ])("names %s", (authMethod, name) => {
    renderWithProviders(<UserAuthMethodTag authMethod={authMethod} />);

    expect(screen.getByText(name)).toBeTruthy();
  });
});
