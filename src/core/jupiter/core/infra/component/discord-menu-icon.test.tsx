import { describe, expect, it } from "vitest";

import { DISCORD_LOGO_PATH } from "#/core/infra/component/discord-logo-path";
import { DiscordMenuIcon } from "#/core/infra/component/discord-menu-icon";
import { renderWithProviders } from "#/core/testing/render";

describe("DiscordMenuIcon", () => {
  it("draws the Discord logo as an icon", async () => {
    const { findByTestId } = renderWithProviders(
      <DiscordMenuIcon data-testid="icon" />,
    );

    const icon = await findByTestId("icon");
    expect(icon.getAttribute("viewBox")).toBe("0 0 127.14 96.36");
    expect(icon.querySelector("path")?.getAttribute("d")).toBe(
      DISCORD_LOGO_PATH,
    );
  });
});
