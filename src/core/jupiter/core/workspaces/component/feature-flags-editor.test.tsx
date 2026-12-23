import {
  FeatureControl,
  Hosting,
  UserFeature,
  WorkspaceFeature,
} from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { renderWithProviders } from "#/core/testing/render";
import {
  UserFeatureFlagsEditor,
  WorkspaceFeatureFlagsEditor,
} from "#/core/workspaces/component/feature-flags-editor";

function allOf<T extends string>(
  features: Record<string, T>,
  value: FeatureControl | boolean,
): Record<string, never> {
  return Object.fromEntries(
    Object.values(features).map((feature) => [feature, value]),
  ) as Record<string, never>;
}

function posted(): string[] {
  return new FormData(document.querySelector("form")!).getAll(
    "featureFlags",
  ) as string[];
}

function showWorkspace(inputsEnabled = true) {
  return renderWithProviders(
    <form>
      <WorkspaceFeatureFlagsEditor
        name="featureFlags"
        inputsEnabled={inputsEnabled}
        hosting={Hosting.HOSTED_GLOBAL}
        featureFlagsControls={{
          controls: {
            ...allOf(WorkspaceFeature, FeatureControl.USER),
            [WorkspaceFeature.TODO_TASK]: FeatureControl.ALWAYS_ON,
            [WorkspaceFeature.SLACK_TASKS]: FeatureControl.ALWAYS_OFF_TECH,
            [WorkspaceFeature.EMAIL_TASKS]: FeatureControl.ALWAYS_OFF_HOSTING,
          },
        }}
        defaultFeatureFlags={{
          ...allOf(WorkspaceFeature, false),
          [WorkspaceFeature.TODO_TASK]: true,
          [WorkspaceFeature.HABITS]: true,
        }}
      />
    </form>,
  );
}

describe("WorkspaceFeatureFlagsEditor", () => {
  it("posts the features that are on, the ones that can't be turned off too", async () => {
    const { user } = showWorkspace();

    expect(posted().sort()).toEqual(
      [WorkspaceFeature.HABITS, WorkspaceFeature.TODO_TASK].sort(),
    );
    await user.click(screen.getByRole("switch", { name: /^Chores/u }));
    await user.click(screen.getByRole("switch", { name: /^Habits/u }));

    expect(posted().sort()).toEqual(
      [WorkspaceFeature.CHORES, WorkspaceFeature.TODO_TASK].sort(),
    );
  });

  it("says why a feature can't be changed", () => {
    showWorkspace();

    expect(
      screen.getByRole("switch", { name: /^Slack Tasks/u }),
    ).toBeDisabled();
    expect(
      document.querySelector(
        "[title='Cannot enable, due to the hosting mode being Hosted globally']",
      ),
    ).not.toBeNull();
    expect(
      document.querySelector(
        "[title='Cannot enable, due to Thrive technical issues']",
      ),
    ).not.toBeNull();
    expect(
      document.querySelector(
        "[title='Cannot disable, because this feature is necessary']",
      ),
    ).not.toBeNull();
  });

  it("changes nothing when inputs are off", () => {
    showWorkspace(false);

    expect(screen.getByRole("switch", { name: /^Chores/u })).toBeDisabled();
  });
});

describe("UserFeatureFlagsEditor", () => {
  it("turns the user's features on and off", async () => {
    const { user } = renderWithProviders(
      <form>
        <UserFeatureFlagsEditor
          name="featureFlags"
          inputsEnabled
          hosting={Hosting.SELF_HOSTED}
          featureFlagsControls={{
            controls: allOf(UserFeature, FeatureControl.USER),
          }}
          defaultFeatureFlags={allOf(UserFeature, false)}
        />
      </form>,
    );

    expect(posted()).toEqual([]);
    await user.click(screen.getByRole("switch", { name: /^Gamification/u }));

    expect(posted()).toEqual([UserFeature.GAMIFICATION]);
  });

  it("says when the hosting keeps a feature off", () => {
    renderWithProviders(
      <UserFeatureFlagsEditor
        name="featureFlags"
        inputsEnabled
        hosting={Hosting.SELF_HOSTED}
        featureFlagsControls={{
          controls: allOf(UserFeature, FeatureControl.ALWAYS_OFF_HOSTING),
        }}
        defaultFeatureFlags={allOf(UserFeature, false)}
      />,
    );

    expect(
      screen.getByRole("switch", { name: /^Gamification/u }),
    ).toBeDisabled();
    expect(
      document.querySelector(
        "[title='Cannot enable, due to the hosting mode being Self-hosted']",
      ),
    ).not.toBeNull();
  });
});
