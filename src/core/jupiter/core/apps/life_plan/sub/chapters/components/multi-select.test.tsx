import type { EntityId } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { DateTime } from "luxon";
import { describe, expect, it, vi } from "vitest";

import { ChapterMultiSelect } from "#/core/apps/life_plan/sub/chapters/components/multi-select";
import { aChapter, anAspect } from "#/core/apps/life_plan/testing/life-plan";
import { renderWithProviders } from "#/core/testing/render";

const ASPECTS = [
  anAspect("1", "Life", null, ["2", "3"]),
  anAspect("2", "Health", "1"),
  anAspect("3", "Work", "1"),
];
const CHAPTERS = [
  aChapter("5", "Second job", "3", "absolute-year 2020", "absolute-year 2024"),
  aChapter("6", "First job", "3", "absolute-year 2012", "absolute-year 2020"),
  aChapter("7", "Marathons", "2", "absolute-year 2015", "present"),
];

function value(): string {
  return document.querySelector<HTMLInputElement>("input[name='chapters']")!
    .value;
}

function show(props: Partial<Parameters<typeof ChapterMultiSelect>[0]> = {}) {
  return renderWithProviders(
    <ChapterMultiSelect
      name="chapters"
      label="Chapters"
      inputsEnabled
      disabled={false}
      allChapters={CHAPTERS}
      birthday={DateTime.fromISO("1990-03-12")}
      today={DateTime.fromISO("2026-06-15")}
      allMilestones={[]}
      allAspects={ASPECTS}
      {...props}
    />,
  );
}

describe("ChapterMultiSelect", () => {
  it("picks many of an aspect's chapters, in the order they start", async () => {
    const onChange = vi.fn();
    const { user } = show({ onlyForAspect: "3" as EntityId, onChange });

    await user.click(await screen.findByRole("combobox", { name: "Chapters" }));
    expect(
      screen.getAllByRole("option").map((option) => option.textContent),
    ).toEqual(["First job", "Second job"]);
    await user.click(screen.getByRole("option", { name: "Second job" }));
    await user.click(screen.getByRole("option", { name: "First job" }));
    expect(value()).toBe("5,6");
    expect(onChange).toHaveBeenLastCalledWith(["5", "6"]);
  });

  it("picks no more than allowed", async () => {
    const { user } = show({
      defaultValue: ["7" as EntityId],
      maxSelections: 1,
    });

    expect(value()).toBe("7");
    await user.click(await screen.findByRole("combobox", { name: "Chapters" }));
    expect(screen.getByRole("option", { name: "First job" })).toHaveAttribute(
      "aria-disabled",
      "true",
    );
  });
});
