import { Hosting } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { useContext, type ReactNode } from "react";
import { describe, expect, it } from "vitest";
import { GlobalPropertiesContext } from "@jupiter/core/config-client";
import { renderWithProviders } from "@jupiter/core/testing/render";

import UserAlreadyExists from "~/routes/app/lifecycle/util/user-already-exists";

function showOn(hosting: Hosting) {
  function OnHosting({ children }: { children: ReactNode }) {
    const defaults = useContext(GlobalPropertiesContext);
    return (
      <GlobalPropertiesContext.Provider value={{ ...defaults, hosting }}>
        {children}
      </GlobalPropertiesContext.Provider>
    );
  }
  renderWithProviders(
    <OnHosting>
      <UserAlreadyExists />
    </OnHosting>,
  );
}

describe("the page for an account that cannot be used", () => {
  it("says the account was closed, and offers a new workspace where sign up is open", async () => {
    showOn(Hosting.HOSTED_GLOBAL);

    expect(await screen.findByText(/has been archived/)).toBeTruthy();
    expect(
      screen.getByRole("link", { name: "Start a New Workspace" }),
    ).toBeTruthy();
    expect(screen.getByRole("link", { name: "Login" })).toBeTruthy();
  });

  it("offers only to log in on an instance one joins by invite", async () => {
    showOn(Hosting.SELF_HOSTED);

    expect(await screen.findByRole("link", { name: "Login" })).toBeTruthy();
    expect(
      screen.queryByRole("link", { name: "Start a New Workspace" }),
    ).toBeNull();
  });
});
