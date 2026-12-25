import { render } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

// It remembers it has been up and gone, for the whole page: each test starts
// with a page that has not shown it yet.
async function theScreen() {
  vi.resetModules();
  return (await import("#/core/infra/component/startup-loading-screen"))
    .StartupLoadingScreen;
}

function screenElement(): HTMLElement | null {
  return document.getElementById("startup-loading");
}

describe("StartupLoadingScreen", () => {
  let readyState: DocumentReadyState;

  beforeEach(() => {
    readyState = "complete";
    vi.spyOn(document, "readyState", "get").mockImplementation(
      () => readyState,
    );
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("goes once the page has loaded, and is not up again", async () => {
    readyState = "loading";
    const StartupLoadingScreen = await theScreen();
    const { unmount } = render(<StartupLoadingScreen />);

    expect(screenElement()?.getAttribute("role")).toBe("progressbar");
    expect(screenElement()?.classList.contains("startup-loading-done")).toBe(
      false,
    );
    window.dispatchEvent(new Event("load"));
    expect(screenElement()?.classList.contains("startup-loading-done")).toBe(
      true,
    );
    unmount();

    render(<StartupLoadingScreen />);
    expect(screenElement()).toBeNull();
  });

  it("goes at once for a page that loaded already", async () => {
    const StartupLoadingScreen = await theScreen();
    render(<StartupLoadingScreen />);

    expect(screenElement()?.classList.contains("startup-loading-done")).toBe(
      true,
    );
  });

  it("starts the bar where the clock says, before React runs", async () => {
    const StartupLoadingScreen = await theScreen();
    const { container } = render(<StartupLoadingScreen />);
    vi.spyOn(Date, "now").mockReturnValue(1_000_500);

    new Function(container.querySelector("script")!.innerHTML)();
    expect(
      screenElement()?.style.getPropertyValue("--startup-loading-phase"),
    ).toBe(`-${1_000_500 % 1100}ms`);
  });
});
