import { describe, expect, it } from "vitest";

import { appComponentName } from "#/core/app-component";

describe("appComponentName", () => {
  it("names the component an event came from", () => {
    expect(appComponentName("WebUi@1.2.3")).toBe("Web Ui");
    expect(appComponentName("Cli:local")).toBe("Cli");
    expect(appComponentName("Mcp")).toBe("Mcp");
    expect(appComponentName("Api2Server")).toBe("Api2 Server");
  });
});
