import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { GlobalPropertiesContext } from "#/core/config-client";
import { CommunityLink } from "#/core/infra/component/community-link";
import { renderWithProviders } from "#/core/testing/render";

describe("CommunityLink", () => {
  it("opens the community in a tab of its own", async () => {
    renderWithProviders(
      <GlobalPropertiesContext.Provider
        value={
          {
            communityUrl: "https://discord.example/thrive",
          } as React.ContextType<typeof GlobalPropertiesContext>
        }
      >
        <CommunityLink />
      </GlobalPropertiesContext.Provider>,
    );

    const link = await screen.findByRole("link");
    expect(link.getAttribute("href")).toBe("https://discord.example/thrive");
    expect(link.getAttribute("target")).toBe("_blank");
  });
});
