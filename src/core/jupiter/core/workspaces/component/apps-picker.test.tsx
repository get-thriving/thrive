import { FeatureControl, WorkspaceFeature } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { renderWithProviders } from "#/core/testing/render";
import { WorkspaceAppsPicker } from "#/core/workspaces/component/apps-picker";

function allOf<V>(value: V): Record<WorkspaceFeature, V> {
  return Object.fromEntries(
    Object.values(WorkspaceFeature).map((feature) => [feature, value]),
  ) as Record<WorkspaceFeature, V>;
}

function show(
  controls: Partial<Record<WorkspaceFeature, FeatureControl>> = {},
  inputsEnabled = true,
) {
  return renderWithProviders(
    <form>
      <WorkspaceAppsPicker
        name="apps"
        inputsEnabled={inputsEnabled}
        featureFlagsControls={{
          controls: { ...allOf(FeatureControl.USER), ...controls },
        }}
        defaultFeatureFlags={{
          ...allOf(false),
          [WorkspaceFeature.TODO_TASK]: true,
          [WorkspaceFeature.HABITS]: true,
        }}
      />
    </form>,
  );
}

function posted(): string[] {
  return new FormData(document.querySelector("form")!).getAll(
    "apps",
  ) as string[];
}

describe("WorkspaceAppsPicker", () => {
  it("has a tile with an icon for the app of every feature on the rail", () => {
    show();

    const boxes = screen.getAllByRole<HTMLInputElement>("checkbox");

    expect(boxes.map((box) => box.value).sort()).toEqual(
      Object.values(WorkspaceFeature)
        // It has no pages yet (RFC 0002), so nobody can pick it.
        .filter((feature) => feature !== WorkspaceFeature.INITIATIVES)
        .sort(),
    );
    for (const box of boxes) {
      expect(box.closest("label")!.querySelector("svg")).not.toBeNull();
    }
  });

  it("names the apps as the rail does, not as features", () => {
    show();

    expect(screen.getByRole("checkbox", { name: "Todos" })).toBeChecked();
    expect(screen.getByRole("checkbox", { name: "Calendar" })).toBeTruthy();
    expect(screen.queryByText("Todo Tasks")).toBeNull();
    expect(screen.queryByText("Schedule")).toBeNull();
  });

  it("posts the features of the apps picked", async () => {
    const { user } = show();

    await user.click(screen.getByRole("checkbox", { name: "Calendar" }));
    await user.click(screen.getByRole("checkbox", { name: "Habits" }));

    expect(posted()).toEqual([
      WorkspaceFeature.TODO_TASK,
      WorkspaceFeature.SCHEDULE,
    ]);
  });

  it("leaves out the apps that can't be turned on", () => {
    show({
      [WorkspaceFeature.SLACK_TASKS]: FeatureControl.ALWAYS_OFF_TECH,
      [WorkspaceFeature.EMAIL_TASKS]: FeatureControl.ALWAYS_OFF_HOSTING,
    });

    expect(screen.queryByText("Slack Tasks")).toBeNull();
    expect(screen.queryByText("Email Tasks")).toBeNull();
  });

  it("keeps and posts an app that is always on", () => {
    show({ [WorkspaceFeature.TODO_TASK]: FeatureControl.ALWAYS_ON });

    expect(screen.getByRole("checkbox", { name: "Todos" })).toBeDisabled();
    expect(posted()).toContain(WorkspaceFeature.TODO_TASK);
  });

  it("changes nothing when inputs are off", () => {
    show({}, false);

    for (const box of screen.getAllByRole("checkbox")) {
      expect(box).toBeDisabled();
    }
  });
});
