import { InboxTaskStatus } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";
import {
  UPDATE_STATUS_AND_EISEN_PATH,
  useMarkInboxTask,
} from "#/core/common/sub/inbox_tasks/use-mark-inbox-task";
import { renderRoute } from "#/core/testing/render";
import { recordPosts } from "#/core/testing/route-page";

function MarkDone() {
  const mark = useMarkInboxTask();
  return (
    <button onClick={() => mark(anInboxTask("5"), InboxTaskStatus.DONE)}>
      Mark
    </button>
  );
}

describe("useMarkInboxTask", () => {
  it("posts the task's new status, staying on the page", async () => {
    const posts = recordPosts();
    const { user } = renderRoute(
      { default: MarkDone },
      {
        path: "/app/workspace/x",
        loaderData: {},
        routes: [{ path: UPDATE_STATUS_AND_EISEN_PATH, action: posts.action }],
      },
    );

    await user.click(await screen.findByRole("button", { name: "Mark" }));

    await expect
      .poll(() => posts.last())
      .toEqual({ id: "5", status: InboxTaskStatus.DONE });
    expect(screen.getByRole("button", { name: "Mark" })).toBeTruthy();
  });
});
