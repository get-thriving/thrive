import {
  Difficulty,
  Eisen,
  InboxTaskStatus,
  Schedulability,
} from "@jupiter/webapi-client";
import type { ADate, InboxTaskName } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { aGenerationExtraInfo } from "#/core/push_integrations/testing/push-task";
import { renderWithProviders } from "#/core/testing/render";
import { PushGenerationFields } from "#/core/push_integrations/component/generation-fields";

function field(name: string): HTMLInputElement {
  return document.querySelector(`[name="${name}"]`) as HTMLInputElement;
}

describe("PushGenerationFields", () => {
  it("shows what the task is to be like", () => {
    renderWithProviders(
      <PushGenerationFields
        extraInfo={aGenerationExtraInfo({
          name: "Answer Ann" as InboxTaskName,
          status: InboxTaskStatus.IN_PROGRESS,
          eisen: Eisen.IMPORTANT,
          difficulty: Difficulty.HARD,
          actionable_date: "2026-06-10" as ADate,
          due_date: "2026-06-20" as ADate,
        })}
        schedulingParams={{ schedulability: Schedulability.NOT_SCHEDULABLE }}
        inputsEnabled
      />,
    );

    expect(screen.getByLabelText("Generation Name")).toHaveValue("Answer Ann");
    expect(field("generationStatus").value).toBe(InboxTaskStatus.IN_PROGRESS);
    expect(field("generationEisen").value).toBe(Eisen.IMPORTANT);
    expect(field("generationDifficulty").value).toBe(Difficulty.HARD);
    expect(field("generationActionableDate").value).toBe("2026-06-10");
    expect(field("generationDueDate").value).toBe("2026-06-20");
  });

  it("starts a task not started, with no name or dates, and locks it all when asked", () => {
    renderWithProviders(
      <PushGenerationFields
        extraInfo={aGenerationExtraInfo()}
        schedulingParams={{ schedulability: Schedulability.NOT_SCHEDULABLE }}
        inputsEnabled={false}
      />,
    );

    expect(screen.getByLabelText("Generation Name")).toHaveValue("");
    expect(screen.getByLabelText("Generation Name")).toBeDisabled();
    expect(field("generationStatus").value).toBe(InboxTaskStatus.NOT_STARTED);
    expect(field("generationActionableDate").value).toBe("");
    expect(field("generationDueDate")).toBeDisabled();
  });
});
