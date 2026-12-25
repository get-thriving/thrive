import { Env } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { EnvBanner } from "#/core/infra/component/env-banner";
import { renderWithProviders } from "#/core/testing/render";

describe("EnvBanner", () => {
  it("says a build is not the real one", async () => {
    renderWithProviders(
      <>
        <EnvBanner env={Env.STAGING} />
        <EnvBanner env={Env.LOCAL} />
      </>,
    );

    expect(
      await screen.findByText("You are running a staging build"),
    ).toBeTruthy();
    expect(screen.getByText("You are running a local build")).toBeTruthy();
  });

  it("says nothing in production", async () => {
    renderWithProviders(
      <>
        <EnvBanner env={Env.PRODUCTION} />
        <p>page</p>
      </>,
    );

    await screen.findByText("page");
    expect(screen.queryByText(/You are running/u)).toBeNull();
  });
});
