import { Hosting } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { GlobalPropertiesContext } from "#/core/config-client";
import { Title } from "#/core/infra/component/title";
import { renderWithProviders } from "#/core/testing/render";

describe("Title", () => {
  it("names the app as the instance shows it", async () => {
    renderWithProviders(
      <GlobalPropertiesContext.Provider
        value={
          {
            publicName: "Thrive",
            hosting: Hosting.SELF_HOSTED,
            instance: "home",
          } as React.ContextType<typeof GlobalPropertiesContext>
        }
      >
        <Title hideOnSmallScreen />
      </GlobalPropertiesContext.Provider>,
    );

    expect(await screen.findByText("Thrive - home")).toBeTruthy();
  });
});
