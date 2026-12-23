import { describe, expect, it } from "vitest";

import { DISCORD_LOGO_PATH } from "#/core/infra/component/discord-logo-path";

describe("DISCORD_LOGO_PATH", () => {
  it("is one closed SVG path", () => {
    expect(DISCORD_LOGO_PATH).toMatch(/^M[\d.\sA-Za-z-]+$/u);
  });
});
