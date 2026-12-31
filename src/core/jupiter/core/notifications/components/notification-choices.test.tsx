import type { NotificationSettings } from "@jupiter/webapi-client";
import { fireEvent, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { NotificationChoices } from "#/core/notifications/components/notification-choices";
import { aNotificationSettings } from "#/core/notifications/testing/notifications";
import { renderWithProviders } from "#/core/testing/render";
import { recordPosts } from "#/core/testing/route-page";

const PATH = "/app/workspace/account";

function show(overrides: Partial<NotificationSettings> = {}) {
  const posts = recordPosts();
  const { user } = renderWithProviders(
    <NotificationChoices
      action={PATH}
      settings={aNotificationSettings(overrides)}
      inputsEnabled
    />,
    { path: PATH, action: posts.action },
  );
  return { posts, user };
}

function change(name: string, value: string) {
  const time = screen.getByLabelText(`${name} time`, { selector: "input" });
  fireEvent.change(time, { target: { value } });
  return time;
}

describe("the choices about notifications", () => {
  it.each([
    ["Habits of the day", "habits-of-the-day"],
    ["Streak last call", "streak-last-call"],
  ])("turn %s off and on as a row", async (name, row) => {
    const { posts, user } = show();
    const wanted = screen.getByRole("switch", { name });
    expect(wanted).toBeChecked();

    await user.click(wanted);
    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row, isOn: "false" });

    await user.click(wanted);
    await expect.poll(() => posts.last()?.isOn).toBe("true");
  });

  it("have no time to change for one that is off", () => {
    show({ wants_streak_last_call: false });

    expect(
      screen.getByRole("switch", { name: "Streak last call" }),
    ).not.toBeChecked();
    expect(screen.getByLabelText("Streak last call time")).toBeDisabled();
    expect(screen.getByLabelText("Habits of the day time")).toBeEnabled();
  });

  it("save the times as rows of their own, once done with", async () => {
    const { posts } = show();
    expect(
      screen.getByLabelText("Habits of the day time", { selector: "input" }),
    ).toHaveValue("19:00");
    expect(
      screen.getByLabelText("Streak last call time", { selector: "input" }),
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
  ])("hold a time back at '%s'", async (value, why) => {
    const { posts } = show();

    fireEvent.blur(change("Streak last call", value));

    expect(await screen.findByText(why)).toBeTruthy();
    expect(posts.all).toHaveLength(0);
  });
});
