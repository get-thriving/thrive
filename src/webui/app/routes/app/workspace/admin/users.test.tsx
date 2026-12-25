import { screen } from "@testing-library/react";
import { InviteStatus, UserRole } from "@jupiter/webapi-client";
import { describe, expect, it, vi } from "vitest";
import { makeApiError } from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { renderRoute } from "@jupiter/core/testing/render";
import { itExplainsLoadErrors } from "@jupiter/core/testing/route-page";

import * as page from "~/routes/app/workspace/admin/users";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/admin/users";

function withLicense(info: Record<string, unknown>) {
  apiClient.admin.adminFindUsers.mockResolvedValue({
    users: [{ ref_id: "ada" }],
  } as never);
  apiClient.admin.adminFindInvites.mockResolvedValue({
    invites: [{ ref_id: "i" }],
  } as never);
  apiClient.admin.adminLoadLicenseInfo.mockResolvedValue({
    seats_used: 2,
    ...info,
  } as never);
}

describe("the instance's users", () => {
  it("loads the users, the invites and the seats the access allows", async () => {
    withLicense({ access: { seats: 5 }, current: { seats: 9 } });

    expect(await page.loader(loaderArgs(PATH))).toEqual({
      users: [{ ref_id: "ada" }],
      invites: [{ ref_id: "i" }],
      seatsUsed: 2,
      seats: 5,
    });
  });

  it.each([
    [{ access: {}, current: { seats: 9 } }, 9],
    [{ access: {}, current: null }, null],
  ])(
    "falls back on the current license's seats, then none: %j",
    async (info, seats) => {
      withLicense(info);

      expect(await page.loader(loaderArgs(PATH))).toMatchObject({ seats });
    },
  );
});

describe("the users page, shown", () => {
  function showUsers(rest: Record<string, unknown> = {}) {
    return renderRoute(page, {
      path: PATH,
      loaderData: {
        users: [
          {
            ref_id: "1",
            name: "Ada",
            email_address: "ada@example.com",
            role: UserRole.ADMIN,
            created_time: "2026-06-01T09:00:00Z",
          },
          {
            ref_id: "2",
            name: "Grace",
            email_address: "grace@example.com",
            role: UserRole.STANDARD,
            created_time: "2026-06-02T09:00:00Z",
          },
        ],
        invites: [],
        seatsUsed: 2,
        seats: 5,
        ...rest,
      },
    });
  }

  it("lists the users, the admin and the one looking", async () => {
    showUsers();

    expect(
      await screen.findByText(/Grace \(grace@example.com\)/u),
    ).toBeTruthy();
    expect(screen.getByText(/2 of 5 seats used/u)).toBeTruthy();
    expect(screen.getByText("you")).toBeTruthy();
    expect(screen.getByText(/No invites yet/u)).toBeTruthy();
    expect(screen.getByRole("link", { name: "Invite" })).toHaveAttribute(
      "href",
      "/app/workspace/admin/users/invite",
    );
  });

  it("lists the invites, and the seats with no limit", async () => {
    showUsers({
      seats: null,
      invites: [
        {
          ref_id: "i",
          email_address: "lin@example.com",
          status: InviteStatus.PENDING,
          created_time: "2026-06-03T09:00:00Z",
        },
        {
          ref_id: "j",
          email_address: "max@example.com",
          status: InviteStatus.USED,
          created_time: "2026-06-03T09:00:00Z",
        },
      ],
    });

    expect(await screen.findByText(/lin@example.com/u)).toBeTruthy();
    expect(screen.getByText(/max@example.com/u)).toBeTruthy();
    expect(screen.getByText(/^2 seats used/u)).toBeTruthy();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error loading the users! Please try again!",
  });
});

describe("loading the users page, failing", () => {
  it("passes on what the WebAPI refused", async () => {
    withLicense({ access: { seats: 5 } });
    apiClient.admin.adminFindUsers.mockRejectedValue(makeApiError(500));

    await expect(page.loader(loaderArgs(PATH))).rejects.toMatchObject({
      status: 500,
    });
  });
});
