import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { renderRoute } from "@jupiter/core/testing/render";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import {
  itExplainsLoadErrors,
  recordPosts,
} from "@jupiter/core/testing/route-page";
import { aDevice } from "@jupiter/core/users/sub/device/testing/device";

import * as page from "~/routes/app/workspace/account/devices/$id";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/account/devices/1";
const PATTERN = "/app/workspace/account/devices/:id";
const PARAMS = { id: "1" };
const NEW_NAME = { intent: "row", row: "name", name: "Work laptop" };

describe("the device page's data", () => {
  it("is the device", async () => {
    apiClient.users.deviceLoad.mockResolvedValue({ device: aDevice() });

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toEqual({
      device: aDevice(),
    });
    expect(apiClient.users.deviceLoad).toHaveBeenCalledWith({ ref_id: "1" });
  });

  it("is not found for a device that is not there", async () => {
    apiClient.users.deviceLoad.mockRejectedValue(makeApiError(404));

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it("takes a new name, and stays", async () => {
    apiClient.users.deviceRename.mockResolvedValue({} as never);

    const result = await page.action(actionArgs(PATH, NEW_NAME, PARAMS));

    expect(apiClient.users.deviceRename).toHaveBeenCalledWith({
      ref_id: "1",
      name: "Work laptop",
    });
    expect(result).toEqual({ theType: "no-error-no-data" });
  });

  it("says what the WebAPI refused about the name", async () => {
    apiClient.users.deviceRename.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(await page.action(actionArgs(PATH, NEW_NAME, PARAMS))).toMatchObject(
      { theType: "some-error-no-data" },
    );
  });
});

describe("the device page", () => {
  function showDevice() {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: PATH,
      pattern: PATTERN,
      loaderData: { device: aDevice() },
      action: posts.action,
    });
    return { posts, ...rendered };
  }

  it("shows what the device is, and saves a new name as a row", async () => {
    const { posts, user } = showDevice();

    const name = await screen.findByRole("textbox", { name: "Name" });
    expect(name).toHaveValue("Chrome on Windows");
    expect(screen.getByText("Browser on Windows")).toBeTruthy();
    expect(screen.getByText("First used Jan 2, 2026")).toBeTruthy();
    expect(screen.getByText("Last used Jun 5, 2026")).toBeTruthy();
    await user.clear(name);
    await user.type(name, "Work laptop{Enter}");

    await expect.poll(() => posts.last()).toEqual(NEW_NAME);
  });

  it("posts no empty name", async () => {
    const { posts, user } = showDevice();

    const name = await screen.findByRole("textbox", { name: "Name" });
    await user.clear(name);
    await user.type(name, "{Enter}");

    expect(await screen.findByText(/A device needs a name/u)).toBeTruthy();
    expect(posts.all).toHaveLength(0);
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    notFound: "Could not find device 1!",
    error: "There was an error loading the device! Please try again!",
  });
});
