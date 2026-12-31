import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { renderWithProviders } from "#/core/testing/render";
import { DeviceView } from "#/core/users/sub/device/components/device-view";
import { aDevice } from "#/core/users/sub/device/testing/device";

describe("DeviceView", () => {
  it("shows what a device is and when it was last used", () => {
    renderWithProviders(
      <DeviceView device={aDevice()} isCurrent={false} isNotified={false} />,
    );

    expect(screen.getByText("Chrome on Windows")).toBeTruthy();
    expect(
      screen.getByText("Browser on Windows. Last used Jun 5, 2026."),
    ).toBeTruthy();
    expect(screen.queryByText("This device")).toBeNull();
    expect(screen.queryByText("Notifications on")).toBeNull();
  });

  it("marks the one in use, and one that gets notifications", () => {
    renderWithProviders(<DeviceView device={aDevice()} isCurrent isNotified />);

    expect(screen.getByText("This device")).toBeTruthy();
    expect(screen.getByText("Notifications on")).toBeTruthy();
  });
});
