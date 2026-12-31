import { screen } from "@testing-library/react";
import { useContext, type ReactNode } from "react";
import { describe, expect, it } from "vitest";
import { renderWithProviders } from "@jupiter/core/testing/render";

import { ServicePropertiesContext } from "~/logic/config";
import Index, { shouldRevalidate } from "~/routes/app/index";

function WithDocs({ children }: { children: ReactNode }) {
  const defaults = useContext(ServicePropertiesContext);
  return (
    <ServicePropertiesContext.Provider
      value={{ ...defaults, docsUrl: "https://docs.example.com" }}
    >
      {children}
    </ServicePropertiesContext.Provider>
  );
}

describe("the app's front page", () => {
  it("leads to the workspace and to the docs", async () => {
    renderWithProviders(
      <WithDocs>
        <Index />
      </WithDocs>,
    );

    expect(
      (
        await screen.findByRole("link", { name: "Go To The Workspace" })
      ).getAttribute("href"),
    ).toBe("/app/workspace");
    expect(
      screen.getByRole("link", { name: "Go To The Docs" }).getAttribute("href"),
    ).toBe("https://docs.example.com");
  });

  it("never loads again", () => {
    expect(shouldRevalidate({} as never)).toBe(false);
  });
});
