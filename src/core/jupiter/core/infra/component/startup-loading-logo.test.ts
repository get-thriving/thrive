import { describe, expect, it } from "vitest";

import { STARTUP_LOADING_LOGO_DATA_URI } from "#/core/infra/component/startup-loading-logo";

describe("STARTUP_LOADING_LOGO_DATA_URI", () => {
  it("is a PNG, inline", () => {
    const [prefix, data] = STARTUP_LOADING_LOGO_DATA_URI.split(",");

    expect(prefix).toBe("data:image/png;base64");
    expect(atob(data).slice(1, 4)).toBe("PNG");
  });
});
