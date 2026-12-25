import type {
  Aspect,
  AspectName,
  AspectSummary,
  EntityId,
} from "@jupiter/webapi-client";
import { InboxTaskStatus } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import type { ComponentProps } from "react";
import { describe, expect, it } from "vitest";

import { aLifePlan, anAspect } from "#/core/apps/life_plan/testing/life-plan";
import { TodoTaskPropertiesEditor } from "#/core/apps/todo/components/properties-editor";
import { aTodoTask } from "#/core/apps/todo/testing/todo-task";
import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

type Props = ComponentProps<typeof TodoTaskPropertiesEditor>;

const ASPECTS = [
  anAspect("1", "Life", null),
  anAspect("2", "Health", "1"),
] as AspectSummary[];

function show(overrides: Partial<Props> = {}) {
  return renderWithProviders(
    <TodoTaskPropertiesEditor
      title="Properties"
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
      inboxTask={anInboxTask("9", { name: "Todo 3" as never })}
      {...overrides}
    />,
  );
}

function valueOf(name: string): string | undefined {
  return document.querySelector<HTMLInputElement>(`input[name='${name}']`)
    ?.value;
}

function intents(): string[] {
  return screen
    .getAllByRole("button")
    .filter((button) => button.getAttribute("name") === "intent")
    .map((button) => button.getAttribute("value")!);
}

describe("TodoTaskPropertiesEditor", () => {
  it("shows the todo and its task", async () => {
    show();

    expect(await screen.findByText("Properties")).toBeTruthy();
    expect(valueOf("refId")).toBe("3");
    expect(valueOf("name")).toBe("Todo 3");
    expect(valueOf("status")).toBe(InboxTaskStatus.NOT_STARTED);
    expect(valueOf("aspect")).toBe("2");
    expect(screen.queryByRole("link", { name: "Todo Task" })).toBeNull();
  });

  it.each([
    [
      InboxTaskStatus.NOT_STARTED,
      ["mark-done", "mark-not-done", "start", "block"],
    ],
    [
      InboxTaskStatus.IN_PROGRESS,
      ["mark-done", "mark-not-done", "block", "stop"],
    ],
    [
      InboxTaskStatus.BLOCKED,
      ["mark-done", "mark-not-done", "restart", "stop"],
    ],
    [InboxTaskStatus.DONE, ["reactivate"]],
    [InboxTaskStatus.NOT_DONE, ["reactivate"]],
  ])("offers what a %s task can do next", async (status, next) => {
    show({ inboxTask: anInboxTask("9", { status }) });

    await screen.findByText("Properties");
    expect(intents()).toEqual([
      "update",
      ...next,
      "delay-1-day",
      "delay-1-week",
      "delay-1-month",
    ]);
  });

  it("prefixes its fields and intents when it is one of several on a page", async () => {
    show({
      namePrefix: "todo",
      intentPrefix: "todo",
      showLinkToTodoTask: true,
    });

    await screen.findByText("Properties");
    expect(valueOf("todoRefId")).toBe("3");
    expect(valueOf("todoAspect")).toBe("2");
    expect(intents()).toContain("todo-update");
    expect(intents()).toContain("todo-delay-1-week");
    expect(
      screen.getByRole("link", { name: "Todo Task" }).getAttribute("href"),
    ).toBe("/app/workspace/apps/todos/3");
  });

  it("shows the aspect of a todo shared from another workspace, without changing it", async () => {
    show({
      todoTask: aTodoTask("3", { aspect_ref_id: "50" as EntityId }),
      aspect: {
        ref_id: "50" as EntityId,
        name: "Their aspect" as AspectName,
      } as Aspect,
    });

    await screen.findByText("Properties");
    expect(valueOf("aspect")).toBe("50");
    expect(screen.getByDisplayValue("Their aspect")).toBeTruthy();
    expect(
      (screen.getByDisplayValue("Their aspect") as HTMLInputElement).readOnly,
    ).toBe(true);
  });

  it("lets nothing be done with inputs off", async () => {
    show({ inputsEnabled: false });

    await screen.findByText("Properties");
    const buttons = screen
      .getAllByRole("button")
      .filter((button) => button.getAttribute("name") === "intent");
    expect(buttons.length).toBeGreaterThan(0);
    for (const button of buttons) {
      expect((button as HTMLButtonElement).disabled).toBe(true);
    }
  });
});
