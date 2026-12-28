import { FeatureControl, Hosting, UserFeature } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { renderWithProviders } from "#/core/testing/render";
import { UserFeatureFlagsEditor } from "#/core/workspaces/component/feature-flags-editor";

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

  it.each([
    [
      FeatureControl.ALWAYS_OFF_HOSTING,
      "Cannot enable, due to the hosting mode being Self-hosted",
      [],
    ],
    [
      FeatureControl.ALWAYS_OFF_TECH,
      "Cannot enable, due to Thrive technical issues",
      [],
    ],
    [
      FeatureControl.ALWAYS_ON,
      "Cannot disable, because this feature is necessary",
      [UserFeature.GAMIFICATION],
    ],
  ])("says why a feature can't be changed: %s", (control, why, posts) => {
    renderWithProviders(
      <form>
        <UserFeatureFlagsEditor
          name="featureFlags"
          inputsEnabled
          hosting={Hosting.SELF_HOSTED}
          featureFlagsControls={{ controls: allOf(UserFeature, control) }}
          defaultFeatureFlags={allOf(
            UserFeature,
            control === FeatureControl.ALWAYS_ON,
          )}
        />
      </form>,
    );

    expect(
      screen.getByRole("switch", { name: /^Gamification/u }),
    ).toBeDisabled();
    expect(document.querySelector(`[title='${why}']`)).not.toBeNull();
    expect(posted()).toEqual(posts);
  });

  it("changes nothing when inputs are off", () => {
    renderWithProviders(
      <UserFeatureFlagsEditor
        name="featureFlags"
        inputsEnabled={false}
        hosting={Hosting.SELF_HOSTED}
        featureFlagsControls={{
          controls: allOf(UserFeature, FeatureControl.USER),
        }}
        defaultFeatureFlags={allOf(UserFeature, false)}
      />,
    );

    expect(
      screen.getByRole("switch", { name: /^Gamification/u }),
    ).toBeDisabled();
  });
});
