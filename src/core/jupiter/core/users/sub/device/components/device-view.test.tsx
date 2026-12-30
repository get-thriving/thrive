import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { renderWithProviders } from "#/core/testing/render";
import { DeviceView } from "#/core/users/sub/device/components/device-view";
import { aDevice } from "#/core/users/sub/device/testing/device";

describe("DeviceView", () => {
  it("shows what a device is and when it was last used", () => {
    renderWithProviders(<DeviceView device={aDevice()} isCurrent={false} />);

    expect(screen.getByText("Chrome on Windows")).toBeTruthy();
    expect(
      screen.getByText("Browser on Windows. Last used Jun 5, 2026."),
    ).toBeTruthy();
    expect(screen.queryByText("This device")).toBeNull();
  });

  it("marks the one in use", () => {
    renderWithProviders(<DeviceView device={aDevice()} isCurrent />);

    expect(screen.getByText("This device")).toBeTruthy();
  });
});
