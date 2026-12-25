import type {
  ADate,
  AspectSummary,
  EntityId,
  InboxTaskName,
} from "@jupiter/webapi-client";
import {
  Eisen,
  InboxTaskStatus,
  Schedulability,
  WorkspaceFeature,
} from "@jupiter/webapi-client";
import { fireEvent, screen, within } from "@testing-library/react";
import type { ComponentProps } from "react";
import { describe, expect, it } from "vitest";

import { aLifePlan, anAspect } from "#/core/apps/life_plan/testing/life-plan";
import { TodoTaskInlineEditor } from "#/core/apps/todo/components/inline-editor";
import { aTodoTask } from "#/core/apps/todo/testing/todo-task";
import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";
import { renderWithProviders } from "#/core/testing/render";
import { recordPosts } from "#/core/testing/route-page";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

type Props = ComponentProps<typeof TodoTaskInlineEditor>;

const PATH = "/app/workspace/apps/todos/3";

const ASPECTS = [
  anAspect("1", "Life", null),
  anAspect("2", "Health", "1"),
] as AspectSummary[];

function show(
  overrides: Partial<Props> = {},
  answer: unknown = { theType: "no-error-some-data", data: {} },
) {
  const posts = recordPosts(answer);
  const rendered = renderWithProviders(
    <TodoTaskInlineEditor
      action={PATH}
      topLevelInfo={makeTopLevelInfo()}
      lifePlan={aLifePlan()}
      allAspects={ASPECTS}
      allChapters={[]}
      allGoals={[]}
      allMilestones={[]}
      allTags={[]}
      tags={[]}
      allContacts={[]}
      contacts={[]}
      inputsEnabled={true}
      todoTask={aTodoTask("3", { aspect_ref_id: "2" as EntityId })}
      inboxTask={anInboxTask("9", {
        name: "Write the report" as InboxTaskName,
        actionable_date: "2026-06-01" as ADate,
        due_date: "2026-06-04" as ADate,
      })}
      {...overrides}
    />,
    { path: PATH, action: posts.action },
  );
  return { ...rendered, posts };
}

function row(id: string): HTMLElement {
  return document.querySelector<HTMLElement>(`[data-inline-row='${id}']`)!;
}

describe("TodoTaskInlineEditor", () => {
  it("shows the todo and its task, with no Save", async () => {
    show();

    expect(await screen.findByRole("textbox", { name: "Name" })).toHaveValue(
      "Write the report",
    );
    expect(
      within(row("status")).getByText("Status · Not Started"),
    ).toBeTruthy();
    expect(
      within(row("status"))
        .getAllByRole("button")
        .map((button) => button.textContent),
    ).toEqual(["Mark Done", "Mark Not Done", "Start", "Block"]);
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
  });

  it("saves a priority picked, as its row alone", async () => {
    const { user, posts } = show();

    await user.click(document.getElementById("eisen-urgent")!);

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "row",
        row: "eisen",
        eisen: Eisen.URGENT,
      });
    await expect
      .poll(() => row("eisen").getAttribute("data-inline-state"))
      .toBe("saved");
    expect(within(row("eisen")).getByText("✓ Saved")).toBeTruthy();
    expect(posts.all).toHaveLength(1);
  });

  it("marks it done from the status row, then offers to reactivate it", async () => {
    const { user, posts } = show();

    await user.click(
      within(row("status")).getByRole("button", { name: "Mark Done" }),
    );

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "row",
        row: "status",
        status: InboxTaskStatus.DONE,
      });
    expect(within(row("status")).getByText("Status · Done")).toBeTruthy();
    expect(
      within(row("status")).getByRole("button", { name: "Reactivate" }),
    ).toBeTruthy();
  });

  it("starts it, and blocks it once started", async () => {
    const { user, posts } = show();

    await user.click(
      within(row("status")).getByRole("button", { name: "Start" }),
    );
    await expect
      .poll(() => posts.last())
      .toMatchObject({ row: "status", status: InboxTaskStatus.IN_PROGRESS });
    await expect
      .poll(() => row("status").getAttribute("data-inline-state"))
      .toBe("saved");

    await user.click(
      within(row("status")).getByRole("button", { name: "Block" }),
    );
    await expect
      .poll(() => posts.last())
      .toMatchObject({ row: "status", status: InboxTaskStatus.BLOCKED });
  });

  it("keeps the key toggle next to the name, saving it on its own", async () => {
    const { user, posts } = show();

    const name = await screen.findByRole("textbox", { name: "Name" });
    const keyRow = screen.getByRole("group", { name: "Key" });
    expect(row("name").contains(keyRow)).toBe(true);
    expect(row("name").contains(name)).toBe(true);

    await user.click(within(keyRow).getByRole("button", { name: "Key" }));

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "key", isKey: "true" });
  });

  it("leaves out the calendar row without the calendar", async () => {
    show({
      topLevelInfo: makeTopLevelInfo({
        workspace: aWorkspace([WorkspaceFeature.SCHEDULE]),
      }),
    });

    await screen.findByRole("textbox", { name: "Name" });
    expect(row("calendar")).toBeNull();
  });

  it("saves the name once it is typed, not on every key", async () => {
    const { user, posts } = show();
    const name = await screen.findByRole("textbox", { name: "Name" });

    await user.clear(name);
    await user.type(name, "Send the report{Enter}");

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "row",
        row: "name",
        name: "Send the report",
      });
    expect(posts.all).toHaveLength(1);
  });

  it("holds a name left empty, and puts the saved one back", async () => {
    const { user, posts } = show();
    const name = await screen.findByRole("textbox", { name: "Name" });

    await user.clear(name);
    await user.tab();

    expect(row("name").getAttribute("data-inline-state")).toBe("held");
    expect(within(row("name")).getByRole("alert").textContent).toContain(
      "A todo needs a name",
    );
    expect(posts.all).toHaveLength(0);

    await user.click(
      within(row("name")).getByRole("button", { name: "Put back" }),
    );

    expect(name).toHaveValue("Write the report");
    expect(row("name").getAttribute("data-inline-state")).toBe("idle");
  });

  it("holds dates the WebAPI would refuse, and sends them once fixed", async () => {
    const { posts } = show();
    const [actionable, due] = within(row("dates")).getAllByDisplayValue(
      /2026-06-0/u,
    );

    // As a date picker does: the whole date at once.
    fireEvent.change(actionable, { target: { value: "2026-06-10" } });

    expect(row("dates").getAttribute("data-inline-state")).toBe("held");
    expect(posts.all).toHaveLength(0);

    fireEvent.change(due, { target: { value: "2026-06-12" } });

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "row",
        row: "dates",
        actionableDate: "2026-06-10",
        dueDate: "2026-06-12",
      });
  });

  it("puts it off from today, keeping the gap to its due date", async () => {
    const { user, posts } = show();

    await user.click(within(row("dates")).getByRole("button", { name: "+1w" }));

    // Today is 2026-06-15 for a test; it was due three days after it was
    // actionable.
    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "row",
        row: "dates",
        actionableDate: "2026-06-22",
        dueDate: "2026-06-25",
      });
  });

  it("puts back the value from before a change saved", async () => {
    const { user, posts } = show();

    await user.click(document.getElementById("difficulty-hard")!);
    await expect.poll(() => posts.all.length).toBe(1);

    await user.click(
      await within(row("difficulty")).findByRole("button", { name: "↺ Undo" }),
    );

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "row",
        row: "difficulty",
        difficulty: "easy",
      });
  });

  it("says what was refused, and sends it again on Retry", async () => {
    const { user, posts } = show(
      {},
      {
        theType: "some-error-no-data",
        globalError: null,
        fieldErrors: { "/eisen": "Not now" },
      },
    );

    await user.click(document.getElementById("eisen-important")!);

    await expect
      .poll(() => row("eisen").getAttribute("data-inline-state"))
      .toBe("failed");
    expect(within(row("eisen")).getByRole("alert").textContent).toContain(
      "Not now",
    );

    await user.click(
      within(row("eisen")).getByRole("button", { name: "Retry" }),
    );

    await expect.poll(() => posts.all.length).toBe(2);
    expect(posts.last()).toEqual(posts.all[0]);
  });

  it("files it under another aspect with the chapter and goal cleared, in one save", async () => {
    const { user, posts } = show({
      todoTask: aTodoTask("3", {
        aspect_ref_id: "2" as EntityId,
        chapter_ref_id: "5" as EntityId,
      }),
    });

    await user.click(within(row("life-plan")).getAllByRole("combobox")[0]);
    await user.click(await screen.findByRole("option", { name: /Life/u }));

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "row",
        row: "life-plan",
        aspect: "1",
        chapter: "",
        goal: "",
      });
    expect(posts.all).toHaveLength(1);
  });

  it("saves the calendar once changes stop", async () => {
    const { user, posts } = show();

    await user.click(
      within(row("calendar")).getByRole("button", { name: /^Schedulable/u }),
    );

    await expect
      .poll(() => posts.last(), { timeout: 2000 })
      .toMatchObject({
        intent: "row",
        row: "calendar",
        schedulability: Schedulability.SCHEDULABLE,
      });
  });

  it("changes nothing for someone who may only read it", async () => {
    show({ inputsEnabled: false });

    expect(await screen.findByRole("textbox", { name: "Name" })).toBeDisabled();
    expect(
      within(row("status")).getByRole("button", { name: "Mark Done" }),
    ).toBeDisabled();
  });

  it("asks for no life plan when the workspace has none", async () => {
    show({
      topLevelInfo: makeTopLevelInfo({
        workspace: aWorkspace([WorkspaceFeature.LIFE_PLAN]),
      }),
    });

    await screen.findByRole("textbox", { name: "Name" });
    expect(row("life-plan")).toBeNull();
  });
});
