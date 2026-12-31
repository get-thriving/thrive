import type { EntityId, EntityName } from "@jupiter/webapi-client";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import type { ComponentProps } from "react";
import { describe, expect, it } from "vitest";

import { QuestionList } from "#/core/common/component/question-list";
import { renderWithProviders } from "#/core/testing/render";

function question(refId: string, name: string) {
  return { ref_id: refId as EntityId, name: name as EntityName };
}

function show(overrides: Partial<ComponentProps<typeof QuestionList>> = {}) {
  return renderWithProviders(
    <QuestionList
      idPrefix="journal-question"
      linkPrefix="/app/workspace/apps/journals/questions"
      period={RecurringTaskPeriod.WEEKLY}
      questions={[question("b", "Best moment?"), question("a", "Any regrets?")]}
      orderOfQuestions={["a", "b"] as EntityId[]}
      inputsEnabled={true}
      {...overrides}
    />,
  );
}

function intentOf(name: string): unknown {
  const value = screen.getByRole("button", { name }).getAttribute("value")!;
  return JSON.parse(value.slice(value.indexOf(":") + 1));
}

describe("QuestionList", () => {
  it("lists the questions of the period in their order", async () => {
    show();

    expect(await screen.findByText("Weekly Questions")).toBeTruthy();
    expect(
      screen.getAllByRole("link").map((link) => link.getAttribute("href")),
    ).toEqual([
      "/app/workspace/apps/journals/questions/a",
      "/app/workspace/apps/journals/questions/b",
    ]);
  });

  it("posts the order with a question moved up or down", () => {
    show();

    expect(intentOf("Move Best moment? up")).toMatchObject({
      newOrderOfQuestions: ["b", "a"],
    });
    expect(intentOf("Move Any regrets? down")).toMatchObject({
      period: RecurringTaskPeriod.WEEKLY,
      newOrderOfQuestions: ["b", "a"],
    });
    expect(intentOf("Move Any regrets? up")).toMatchObject({
      newOrderOfQuestions: ["a", "b"],
    });
  });

  it("moves nothing when inputs are off", () => {
    show({ inputsEnabled: false });

    expect(
      screen.getByRole("button", { name: "Move Best moment? up" }),
    ).toBeDisabled();
  });
});
