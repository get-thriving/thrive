import { InboxTaskStatus } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";
import { recordPosts } from "#/core/testing/route-page";
import { renderWithProviders } from "#/core/testing/render";
import { GeneratedInboxTask } from "#/core/push_integrations/component/generated-inbox-task";

const UPDATE = "/app/workspace/core/inbox-tasks/update-status-and-eisen";

function show(
  inboxTask: Parameters<typeof GeneratedInboxTask>[0]["inboxTask"],
) {
  const posts = recordPosts();
  const rendered = renderWithProviders(
    <GeneratedInboxTask inboxTask={inboxTask} />,
    { routes: [{ path: UPDATE, action: posts.action }] },
  );
  return { posts, ...rendered };
}

describe("GeneratedInboxTask", () => {
  it("shows nothing until the task is made", () => {
    show(null);

    expect(screen.queryByRole("button", { name: "Mark done" })).toBeNull();
  });

  it.each([
    ["Mark done", InboxTaskStatus.DONE],
    ["Mark not done", InboxTaskStatus.NOT_DONE],
  ])("posts the task's new status on %s", async (button, status) => {
    const { posts, user } = show(anInboxTask("7"));

    await user.click(await screen.findByRole("button", { name: button }));

    await expect.poll(() => posts.last()).toEqual({ id: "7", status });
  });
});
