import { screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { renderWithProviders } from "#/core/testing/render";
import { DeviceList } from "#/core/users/sub/device/components/device-list";
import { aDevice } from "#/core/users/sub/device/testing/device";

const LAPTOP = aDevice({ ref_id: "1", device_id: "laptop" });
const PHONE = aDevice({
  ref_id: "2",
  device_id: "phone",
  name: "Thrive on iPhone",
});

describe("DeviceList", () => {
  it("leads to each device, and marks the one in use and the notified ones", () => {
    renderWithProviders(
      <DeviceList
        devices={[LAPTOP, PHONE]}
        currentDeviceId="phone"
        notifiedDeviceRefIds={["1"]}
      />,
    );

    const phone = screen.getByRole("link", { name: /iPhone/u });
    expect(phone).toHaveAttribute("href", "/app/workspace/account/devices/2");
    expect(within(phone).getByText("This device")).toBeTruthy();
    expect(within(phone).queryByText("Notifications on")).toBeNull();
    const laptop = screen.getByRole("link", { name: /Chrome on Windows/u });
    expect(within(laptop).queryByText("This device")).toBeNull();
    expect(within(laptop).getByText("Notifications on")).toBeTruthy();
  });

  it("marks none when this one is not known yet", () => {
    renderWithProviders(<DeviceList devices={[LAPTOP]} />);

    expect(screen.queryByText("This device")).toBeNull();
  });

  it("says when there are none", () => {
    renderWithProviders(<DeviceList devices={[]} />);

    expect(screen.getByText(/There are none yet/u)).toBeTruthy();
  });
});
