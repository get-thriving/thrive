import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { TodoTaskTag } from "#/core/apps/todo/components/tag";
import { aTodoTask } from "#/core/apps/todo/testing/todo-task";
import { renderWithProviders } from "#/core/testing/render";

describe("TodoTaskTag", () => {
  it("names the todo task", async () => {
    renderWithProviders(<TodoTaskTag todoTask={aTodoTask("3")} />);

    expect(await screen.findByText("Todo 3")).toBeTruthy();
  });
});
