import { screen } from "@testing-library/react";
import {
  AccessState,
  AppShell,
  LicenseSource,
  LicenseStatus,
} from "@jupiter/webapi-client";
import { FrontDoorInfoContext } from "@jupiter/core/infra/frontdoor-info-context";
import type { ReactNode } from "react";
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import { renderRoute } from "@jupiter/core/testing/render";
import { itExplainsLoadErrors } from "@jupiter/core/testing/route-page";
import { expectPost } from "@jupiter/core/testing/route-cases";

import * as page from "~/routes/app/workspace/admin/license";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/admin/license";

describe("the instance's license page", () => {
  it("loads what the instance is licensed for", async () => {
    apiClient.admin.adminLoadLicenseInfo.mockResolvedValue({
      seats_used: 3,
    } as never);

    expect(await page.loader(loaderArgs(PATH))).toEqual({ seats_used: 3 });
  });

  it("is closed to one who is not an admin", async () => {
    apiClient.admin.adminLoadLicenseInfo.mockRejectedValue(makeApiError(406));

    await expect(page.loader(loaderArgs(PATH))).rejects.toBeInstanceOf(
      Response,
    );
  });

  it("uploads a license and reloads what the whole app knows", async () => {
    await expectPost(page.action, {
      path: PATH,
      form: { intent: "upload", token: "lic.sig" },
      calls: "license.uploadLicense",
      with: { token: "lic.sig" },
      to: "/app/workspace/admin/license?invalidateTopLevel=true",
    });
  });

  it("shows why a license was refused", async () => {
    apiClient.license.uploadLicense.mockRejectedValue(
      makeApiError(422, validationErrorBody("token", "Not signed by us")),
    );

    expect(
      await page.action(
        actionArgs(PATH, { intent: "upload", token: "forged" }),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});

const ACME = {
  ref_id: "l",
  licensee_name: "Acme",
  seats: 5,
  source: LicenseSource.UPLOAD,
  status: LicenseStatus.ACTIVE,
  state: AccessState.LICENSED,
  starts_at: "2026-01-01T00:00:00Z",
  ends_at: "2027-01-01T00:00:00Z",
};

function showLicense(
  access: Record<string, unknown> = {},
  rest: Record<string, unknown> = {},
  appShell: AppShell = AppShell.BROWSER,
) {
  function InTheShell(props: { children: ReactNode }) {
    return (
      <FrontDoorInfoContext.Provider
        value={{ clientVersion: "1", appShell } as never}
      >
        {props.children}
      </FrontDoorInfoContext.Provider>
    );
  }
  return renderRoute(page, {
    path: PATH,
    wrapper: InTheShell,
    loaderData: {
      access: {
        state: AccessState.LICENSED,
        seats: 5,
        licensee_name: "Acme",
        ends_at: "2027-01-01T00:00:00Z",
        ...access,
      },
      current: ACME,
      licenses: [ACME],
      seats_used: 2,
      ...rest,
    },
  });
}

describe("the license page, shown", () => {
  it("shows the license in force, the store and its history", async () => {
    showLicense();

    expect(await screen.findByDisplayValue("2 of 5")).toBeTruthy();
    expect(screen.getByLabelText("Valid until")).toBeTruthy();
    expect(screen.getByRole("link", { name: "Open the store" })).toBeTruthy();
    expect(screen.getByText(/Acme — 5 seats/u)).toBeTruthy();
  });

  it.each([
    [AccessState.GRACE, "Grace ends"],
    [AccessState.READ_ONLY, "Ran out"],
  ])("names when a license that is %s ends", async (state, label) => {
    showLicense({ state });

    expect(await screen.findByLabelText(label)).toBeTruthy();
    expect(screen.getByRole("link", { name: "Buy a license" })).toBeTruthy();
  });

  it("asks for a license when there is none, and has no history", async () => {
    showLicense(
      {
        state: AccessState.READ_ONLY,
        seats: null,
        licensee_name: null,
        ends_at: null,
      },
      { current: null, licenses: [] },
    );

    expect(await screen.findByText(/Upload one to carry on/u)).toBeTruthy();
    expect(screen.getAllByDisplayValue("—")).toHaveLength(2);
    expect(screen.getByDisplayValue("2")).toBeTruthy();
    expect(screen.getByText(/No license has been installed/u)).toBeTruthy();
  });

  it("lists past licenses by where they came from, one seat each", async () => {
    showLicense(
      {},
      {
        licenses: [
          ACME,
          {
            ...ACME,
            ref_id: "m",
            licensee_name: null,
            seats: 1,
            status: LicenseStatus.SUPERSEDED,
            state: null,
          },
        ],
      },
    );

    expect(await screen.findByText(/— 1 seat$/u)).toBeTruthy();
  });

  it("neither sells nor takes a license in the store apps", async () => {
    showLicense(
      { state: AccessState.READ_ONLY },
      {},
      AppShell.MOBILE_CAPACITOR,
    );

    expect(
      await screen.findByText("There is no license in force."),
    ).toBeTruthy();
    expect(
      screen.getByText(/can't be bought or added in this app/u),
    ).toBeTruthy();
    expect(screen.queryByRole("link", { name: "Buy a license" })).toBeNull();
    expect(screen.queryByText("Upload a license")).toBeNull();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error loading the license! Please try again!",
  });
});
