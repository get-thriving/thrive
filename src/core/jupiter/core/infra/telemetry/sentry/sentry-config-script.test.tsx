import { render } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import {
  SENTRY_CONFIG_ELEMENT_ID,
  SentryConfigScript,
} from "#/core/infra/telemetry/sentry/sentry-config-script";
import type { SentryConfig } from "#/core/infra/telemetry/sentry/sentry-shared";

const CONFIG: SentryConfig = {
  dsn: "https://key@sentry.example/1",
  environment: "production",
  release: "1.2.3</script><script>alert(1)</script>",
  universe: "thrive",
  instance: "main",
  service: "webui",
};

describe("SentryConfigScript", () => {
  it("is nothing without a config", () => {
    const { container } = render(<SentryConfigScript config={undefined} />);

    expect(container.innerHTML).toBe("");
  });

  it("hands the config over as data, which no value can break out of", () => {
    const { container } = render(<SentryConfigScript config={CONFIG} />);

    const script = container.querySelector(`#${SENTRY_CONFIG_ELEMENT_ID}`)!;
    expect(script.getAttribute("type")).toBe("application/json");
    expect(script.innerHTML).not.toContain("</script>");
    expect(JSON.parse(script.innerHTML)).toEqual(CONFIG);
  });
});
