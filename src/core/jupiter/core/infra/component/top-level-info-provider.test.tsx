import { act, render, screen } from "@testing-library/react";
import { useContext } from "react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { TopLevelInfoProvider } from "#/core/infra/component/top-level-info-provider";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

function Today() {
  return <p>{useContext(TopLevelInfoContext).today}</p>;
}

describe("TopLevelInfoProvider", () => {
  afterEach(() => {
    vi.useRealTimers();
  });

  it("knows today in the user's zone, and moves on with it at midnight", () => {
    vi.useFakeTimers({ toFake: ["Date", "setInterval", "clearInterval"] });
    vi.setSystemTime(new Date("2026-06-15T21:59:59.500Z"));
    const { user: someone, ...info } = makeTopLevelInfo();
    const user = {
      ...someone,
      timezone: "Europe/Bucharest",
    } as typeof someone;

    render(
      <TopLevelInfoProvider {...info} user={user}>
        <Today />
      </TopLevelInfoProvider>,
    );
    expect(screen.getByText("2026-06-16")).toBeTruthy();

    vi.setSystemTime(new Date("2026-06-16T20:59:59.500Z"));
    act(() => {
      vi.advanceTimersByTime(1000);
    });
    expect(screen.getByText("2026-06-17")).toBeTruthy();
  });
});
