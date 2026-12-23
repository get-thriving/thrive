import { render } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { ApplyColorSchemeScript } from "#/core/infra/component/apply-color-scheme-script";
import { OS_COLOR_SCHEME_COOKIE_NAME } from "#/core/infra/names";

function run(followDevice: boolean, dark: boolean) {
  vi.spyOn(window, "matchMedia").mockReturnValue({
    matches: dark,
  } as MediaQueryList);
  const { container } = render(
    <ApplyColorSchemeScript followDevice={followDevice} />,
  );
  // The script is what the browser runs before the page is drawn.
  new Function(container.querySelector("script")!.innerHTML)();
}

describe("ApplyColorSchemeScript", () => {
  afterEach(() => {
    vi.restoreAllMocks();
    document.documentElement.removeAttribute("data-color-scheme");
    document.cookie = `${OS_COLOR_SCHEME_COOKIE_NAME}=; Max-Age=0; Path=/`;
  });

  it("draws the device's scheme for a user who follows it, and keeps it for the server", () => {
    run(true, false);

    expect(document.documentElement.getAttribute("data-color-scheme")).toBe(
      "light",
    );
    expect(document.cookie).toContain(`${OS_COLOR_SCHEME_COOKIE_NAME}=light`);
  });

  it("leaves the scheme a user picked, but still tells the server the device's", () => {
    run(false, true);

    expect(document.documentElement.hasAttribute("data-color-scheme")).toBe(
      false,
    );
    expect(document.cookie).toContain(`${OS_COLOR_SCHEME_COOKIE_NAME}=dark`);
  });
});
