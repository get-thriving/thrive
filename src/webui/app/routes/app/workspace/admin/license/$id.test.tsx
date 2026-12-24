import { screen } from "@testing-library/react";
import {
  AccessState,
  LicenseChannel,
  LicenseSource,
  LicenseStatus,
} from "@jupiter/webapi-client";
import { describe, expect, it, vi } from "vitest";
import { makeApiError } from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { renderRoute } from "@jupiter/core/testing/render";
import { itExplainsLoadErrors } from "@jupiter/core/testing/route-page";

import * as page from "~/routes/app/workspace/admin/license/$id";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/admin/license/l";

describe("a license of the instance", () => {
  it("loads it", async () => {
    apiClient.admin.adminLoadLicense.mockResolvedValue({
      license: { ref_id: "l" },
    } as never);

    expect(await page.loader(loaderArgs(PATH, { id: "l" }))).toEqual({
      license: { ref_id: "l" },
    });
    expect(apiClient.admin.adminLoadLicense).toHaveBeenCalledWith({
      ref_id: "l",
    });
  });

  it("is not found for one that is not there", async () => {
    apiClient.admin.adminLoadLicense.mockRejectedValue(makeApiError(404));

    await expect(
      page.loader(loaderArgs(PATH, { id: "l" })),
    ).rejects.toMatchObject({
      status: 404,
    });
  });
});

describe("the page of a license, shown", () => {
  function showLicense(license: Record<string, unknown> = {}) {
    return renderRoute(page, {
      path: PATH,
      pattern: "/app/workspace/admin/license/:id",
      loaderData: {
        license: {
          ref_id: "l",
          licensee_name: "Acme",
          licensee_email: "it@acme.example",
          state: AccessState.LICENSED,
          status: LicenseStatus.ACTIVE,
          source: LicenseSource.UPLOAD,
          channel: LicenseChannel.SELF_HOSTED,
          seats: 5,
          starts_at: "2026-01-01T00:00:00Z",
          ends_at: "2027-01-01T00:00:00Z",
          grace_days: 14,
          grace_ends_at: "2027-01-15T00:00:00Z",
          installed_time: "2026-01-02T00:00:00Z",
          jti: "lic-1",
          ...license,
        },
      },
    });
  }

  it("shows the license", async () => {
    showLicense();

    expect(await screen.findByDisplayValue("Acme")).toBeTruthy();
    expect(screen.getByDisplayValue("lic-1")).toBeTruthy();
    expect(screen.getByDisplayValue(/^14 days, until/u)).toBeTruthy();
  });

  it("shows one with no licensee, past its state, with one day's grace", async () => {
    showLicense({
      licensee_name: null,
      licensee_email: null,
      state: null,
      status: LicenseStatus.SUPERSEDED,
      grace_days: 1,
    });

    expect((await screen.findAllByDisplayValue("—")).length).toBe(2);
    expect(screen.getByDisplayValue(/^1 day, until/u)).toBeTruthy();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: "/app/workspace/admin/license/:id",
    error: "There was an error loading the license! Please try again!",
  });
});
