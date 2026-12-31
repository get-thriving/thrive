import { render, screen } from "@testing-library/react";
import { renderToString } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { ClientOnly } from "#/core/infra/component/client-only";

describe("ClientOnly", () => {
  it("draws the fallback on the server", () => {
    expect(
      renderToString(
        <ClientOnly fallback={<p>loading</p>}>
          <p>map</p>
        </ClientOnly>,
      ),
    ).toContain("loading");
  });

  it("draws what it holds in the browser, made then if it is a function", () => {
    render(
      <>
        <ClientOnly>
          <p>map</p>
        </ClientOnly>
        <ClientOnly>{() => <p>chart</p>}</ClientOnly>
      </>,
    );

    expect(screen.getByText("map")).toBeTruthy();
    expect(screen.getByText("chart")).toBeTruthy();
  });
});
