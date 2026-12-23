import { render } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { ColorSchemeScript } from "~/components/color-scheme-script";

function runScript() {
  const { container } = render(<ColorSchemeScript />);
  // eslint-disable-next-line @typescript-eslint/no-implied-eval
  new Function(container.querySelector("script")!.innerHTML)();
}

function deviceThatPrefers(dark: boolean) {
  let listener: () => void = () => undefined;
  const query = {
    matches: dark,
    addEventListener: (_: string, on: () => void) => {
      listener = on;
    },
  };
  vi.stubGlobal("matchMedia", () => query);
  return {
    switchTo(nowDark: boolean) {
      query.matches = nowDark;
      listener();
    },
  };
}

describe("the color scheme script", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
    document.documentElement.removeAttribute("data-color-scheme");
  });

  it("draws the page in the scheme the device prefers", () => {
    deviceThatPrefers(false);

    runScript();

    expect(document.documentElement).toHaveAttribute(
      "data-color-scheme",
      "light",
    );
  });

  it("follows the device when it changes", () => {
    const device = deviceThatPrefers(false);
    runScript();

    device.switchTo(true);

    expect(document.documentElement).toHaveAttribute(
      "data-color-scheme",
      "dark",
    );
  });

  it("keeps nothing in a cookie", () => {
    const { container } = render(<ColorSchemeScript />);

    expect(container.innerHTML).not.toContain("cookie");
  });
});
