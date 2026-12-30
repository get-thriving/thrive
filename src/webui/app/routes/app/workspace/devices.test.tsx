import { screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { renderRoute } from "@jupiter/core/testing/render";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { itExplainsLoadErrors } from "@jupiter/core/testing/route-page";
import { currentDeviceId } from "@jupiter/core/users/sub/device/register-device.server";
import { aDevice } from "@jupiter/core/users/sub/device/testing/device";

import * as page from "~/routes/app/workspace/devices";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);
vi.mock("@jupiter/core/users/sub/device/register-device.server", () => ({
  currentDeviceId: vi.fn(async () => undefined),
}));

const PATH = "/app/workspace/devices";
const LAPTOP = aDevice({ ref_id: "1", device_id: "laptop" });
const PHONE = aDevice({
  ref_id: "2",
  device_id: "phone",
  name: "Thrive on iPhone",
});

describe("the devices page", () => {
  it("loads the devices, and which of them this is", async () => {
    apiClient.users.deviceFind.mockResolvedValue({ devices: [LAPTOP, PHONE] });
    vi.mocked(currentDeviceId).mockResolvedValueOnce("phone");

    expect(await page.loader(loaderArgs(PATH))).toEqual({
      devices: [LAPTOP, PHONE],
      currentRefId: "2",
    });
  });

  it("knows none of them as this one before it is registered", async () => {
    apiClient.users.deviceFind.mockResolvedValue({ devices: [LAPTOP] });

    expect(await page.loader(loaderArgs(PATH))).toMatchObject({
      currentRefId: undefined,
    });
  });

  it("shows each device, leading to its page, and marks this one", async () => {
    renderRoute(page, {
      path: PATH,
      loaderData: { devices: [LAPTOP, PHONE], currentRefId: "2" },
    });

    const phone = await screen.findByRole("link", { name: /iPhone/u });
    expect(phone).toHaveAttribute("href", `${PATH}/2`);
    expect(within(phone).getByText("This device")).toBeTruthy();
    const laptop = screen.getByRole("link", { name: /Chrome on Windows/u });
    expect(within(laptop).queryByText("This device")).toBeNull();
  });

  it("says when there are none", async () => {
    renderRoute(page, { path: PATH, loaderData: { devices: [] } });

    expect(await screen.findByText(/There are none yet/u)).toBeTruthy();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error loading your devices! Please try again!",
  });
});
