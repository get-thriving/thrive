import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { AspectTag } from "#/core/apps/life_plan/sub/aspects/component/tag";
import { anAspect } from "#/core/apps/life_plan/testing/life-plan";
import { renderWithProviders } from "#/core/testing/render";

describe("AspectTag", () => {
  it("names the aspect", async () => {
    renderWithProviders(<AspectTag aspect={anAspect("2", "Health", "1")} />);

    expect(await screen.findByText("⭐ Health")).toBeTruthy();
  });
});
