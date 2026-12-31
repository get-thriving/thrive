import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { FakeLink, StandardLink } from "#/core/infra/component/standard-link";
import { renderWithProviders } from "#/core/testing/render";

describe("StandardLink", () => {
  it("is a link to a page of the app", async () => {
    renderWithProviders(
      <StandardLink to="/app/workspace/habits/1" inline="true" light="true">
        Walk
      </StandardLink>,
    );

    expect(
      (await screen.findByRole("link", { name: "Walk" })).getAttribute("href"),
    ).toBe("/app/workspace/habits/1");
  });
});

describe("FakeLink", () => {
  it("looks like a link and leads nowhere", async () => {
    renderWithProviders(<FakeLink singleline="true">Run</FakeLink>);

    expect((await screen.findByText("Run")).tagName).toBe("SPAN");
    expect(screen.queryByRole("link")).toBeNull();
  });
});
