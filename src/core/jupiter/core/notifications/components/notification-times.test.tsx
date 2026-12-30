import { fireEvent, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { NotificationTimes } from "#/core/notifications/components/notification-times";
import { aNotificationSettings } from "#/core/notifications/testing/notifications";
import { renderWithProviders } from "#/core/testing/render";
import { recordPosts } from "#/core/testing/route-page";

const PATH = "/app/workspace/account";

function show() {
  const posts = recordPosts();
  renderWithProviders(
    <NotificationTimes
      action={PATH}
      settings={aNotificationSettings()}
      inputsEnabled
    />,
    { path: PATH, action: posts.action },
  );
  return posts;
}

function change(name: string, value: string) {
  const time = screen.getByLabelText(name, { selector: "input" });
  fireEvent.change(time, { target: { value } });
  return time;
}

describe("the times of the notifications", () => {
  it("save as rows of their own, once done with", async () => {
    const posts = show();
    expect(
      screen.getByLabelText("Habits of the day", { selector: "input" }),
    ).toHaveValue("19:00");
    expect(
      screen.getByLabelText("Streak last call", { selector: "input" }),
    ).toHaveValue("21:30");

    const habits = change("Habits of the day", "20:15");
    expect(posts.all).toHaveLength(0);
    fireEvent.blur(habits);
    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "habits-of-the-day-time", time: "20:15" });

    fireEvent.blur(change("Streak last call", "23:45"));
    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "streak-last-call-time", time: "23:45" });
  });

  it.each([
    ["", /It needs a time/u],
    ["23:55", /at 23:45 at the latest/u],
  ])("are held back at '%s'", async (value, why) => {
    const posts = show();

    fireEvent.blur(change("Streak last call", value));

    expect(await screen.findByText(why)).toBeTruthy();
    expect(posts.all).toHaveLength(0);
  });
});
