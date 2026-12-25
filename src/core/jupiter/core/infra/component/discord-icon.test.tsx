import { render } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import DiscordIcon from "#/core/infra/component/discord-icon";
import { DISCORD_LOGO_PATH } from "#/core/infra/component/discord-logo-path";

describe("DiscordIcon", () => {
  it("draws the Discord logo in the text's color", () => {
    const { container } = render(<DiscordIcon width={24} />);

    const path = container.querySelector("path")!;
    expect(path.getAttribute("d")).toBe(DISCORD_LOGO_PATH);
    expect(path.style.fill).toBe("currentColor");
    expect(container.querySelector("svg")?.getAttribute("width")).toBe("24");
  });
});
