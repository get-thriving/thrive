import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs } from "@jupiter/core/testing/route-args";
import { renderRoute } from "@jupiter/core/testing/render";
import {
  itExplainsLoadErrors,
  recordPosts,
} from "@jupiter/core/testing/route-page";
import { expectPost, locationOf } from "@jupiter/core/testing/route-cases";
import { ScheduleStreamColor } from "@jupiter/webapi-client";
import { CREATE_AND_ANOTHER_INTENT } from "@jupiter/core/infra/create-and-another";

import * as page from "~/routes/app/workspace/calendar/schedule/stream/new";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/calendar/schedule/stream/new?date=2026-06-15";
const FORM = { name: "Gym", color: ScheduleStreamColor.GREEN };

describe("the new schedule stream page", () => {
  it("makes the stream and opens it, keeping the query", async () => {
    await expectPost(page.action, {
      path: PATH,
      form: FORM,
      calls: "schedule.scheduleStreamCreateForUser",
      with: { name: "Gym", color: ScheduleStreamColor.GREEN },
      returns: { new_schedule_stream: { ref_id: "s" } },
      to: "/app/workspace/calendar/schedule/stream/s?date=2026-06-15",
    });
  });

  it("comes back to make another", async () => {
    apiClient.schedule.scheduleStreamCreateForUser.mockResolvedValue({
      new_schedule_stream: { ref_id: "s" },
    } as never);

    const result = await page.action(
      actionArgs(PATH, { intent: CREATE_AND_ANOTHER_INTENT, ...FORM }),
    );

    expect(locationOf(result)).toMatch(/stream\/new\?/u);
  });

  it("refuses a color it does not know", async () => {
    await expect(
      page.action(actionArgs(PATH, { name: "Gym", color: "plaid" })),
    ).rejects.toMatchObject({ status: 400 });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.schedule.scheduleStreamCreateForUser.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(await page.action(actionArgs(PATH, FORM))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});

describe("the new schedule stream page, shown", () => {
  const NEW = "/app/workspace/calendar/schedule/stream/new";

  it.each([
    ["Create", "create"],
    ["Create & Another", "create-and-another"],
  ])(
    "makes a stream of the name and color one picks, with %s",
    async (button, intent) => {
      const posts = recordPosts();
      const { user } = renderRoute(page, {
        path: PATH,
        pattern: NEW,
        loaderData: null,
        action: posts.action,
      });

      await user.type(
        await screen.findByRole("textbox", { name: "Name" }),
        "Gym",
      );
      await user.click(screen.getByRole("combobox", { name: "Color" }));
      await user.click(screen.getByRole("option", { name: "Green" }));
      await user.click(screen.getByRole("button", { name: button }));

      await expect
        .poll(() => posts.last())
        .toMatchObject({
          intent,
          name: "Gym",
          color: ScheduleStreamColor.GREEN,
        });
    },
  );

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: NEW,
    error: "There was an error creating the schedule stream! Please try again!",
  });
});
