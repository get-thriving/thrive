import { screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { ADate, Timestamp } from "@jupiter/webapi-client";

import { TimeDiffTag } from "#/core/common/component/time-diff-tag";
import { renderWithProviders } from "#/core/testing/render";

const TODAY = "2026-06-15" as ADate;

afterEach(() => {
  vi.useRealTimers();
});

describe("TimeDiffTag", () => {
  it("says how long ago in years, months and days", async () => {
    renderWithProviders(
      <>
        <TimeDiffTag
          today={TODAY}
          labelPrefix="Collected"
          collectionTime={"2025-04-10" as ADate}
        />
        <TimeDiffTag
          today={TODAY}
          labelPrefix="Last modified"
          collectionTime={"2026-06-15" as ADate}
        />
      </>,
    );

    expect(await screen.findByText("Collected 1y 2m 5d ago")).toBeTruthy();
    // "Last modified" reads as just "Modified".
    expect(screen.getByText("Modified today")).toBeTruthy();
  });

  it("says only the largest unit when compact", async () => {
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(new Date("2026-06-15T12:00:00Z"));
    renderWithProviders(
      <>
        <TimeDiffTag
          today={TODAY}
          labelPrefix="Seen"
          collectionTime={"2024-01-01T00:00:00Z" as Timestamp}
          compact
        />
        <TimeDiffTag
          today={TODAY}
          labelPrefix="Read"
          collectionTime={"2026-03-01T00:00:00Z" as Timestamp}
          compact
        />
        <TimeDiffTag
          today={TODAY}
          labelPrefix="Done"
          collectionTime={"2026-06-12T00:00:00Z" as Timestamp}
          compact
        />
        <TimeDiffTag
          today={TODAY}
          labelPrefix="Synced"
          collectionTime={"2026-06-15T07:00:00Z" as Timestamp}
          compact
        />
        <TimeDiffTag
          today={TODAY}
          labelPrefix="Saved"
          collectionTime={"2026-06-15T11:45:00Z" as Timestamp}
          compact
        />
        <TimeDiffTag
          today={TODAY}
          labelPrefix="Planned"
          collectionTime={"2026-07-01T00:00:00Z" as Timestamp}
          compact
        />
      </>,
    );

    expect(await screen.findByText("Seen 2y ago")).toBeTruthy();
    expect(screen.getByText("Read 3m ago")).toBeTruthy();
    expect(screen.getByText("Done 3d ago")).toBeTruthy();
    expect(screen.getByText("Synced 5h ago")).toBeTruthy();
    expect(screen.getByText("Saved 15min ago")).toBeTruthy();
    expect(screen.getByText("Planned today")).toBeTruthy();
  });
});
