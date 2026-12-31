import type { EntityId } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { DateTime } from "luxon";
import { describe, expect, it, vi } from "vitest";

import { ChapterSelect } from "#/core/apps/life_plan/sub/chapters/components/select";
import { aChapter, anAspect } from "#/core/apps/life_plan/testing/life-plan";
import { renderWithProviders } from "#/core/testing/render";

const ASPECTS = [
  anAspect("1", "Life", null, ["2", "3"]),
  anAspect("2", "Health", "1"),
  anAspect("3", "Work", "1"),
];
// Work's chapters, out of order, and one of Health's.
const CHAPTERS = [
  aChapter("5", "Second job", "3", "absolute-year 2020", "absolute-year 2024"),
  aChapter("6", "First job", "3", "absolute-year 2012", "absolute-year 2020"),
  aChapter("7", "Marathons", "2", "absolute-year 2015", "present"),
];

function show(props: Partial<Parameters<typeof ChapterSelect>[0]> = {}) {
  return renderWithProviders(
    <ChapterSelect
      name="chapter"
      label="Chapter"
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

function value(): string {
  return document.querySelector<HTMLInputElement>("input[name='chapter']")!
    .value;
}

describe("ChapterSelect", () => {
  it("lists the chapters by aspect, then by when they start", async () => {
    const { user } = show();

    await user.click(await screen.findByRole("combobox", { name: "Chapter" }));
    expect(
      screen.getAllByRole("option").map((option) => option.textContent),
    ).toEqual(["Marathons", "First job", "Second job"]);
  });

  it("lists only the chapters of an aspect, and picks one", async () => {
    const onChange = vi.fn();
    const { user } = show({
      onlyForAspect: "3" as EntityId,
      defaultValue: "5" as EntityId,
      onChange,
    });

    const field = await screen.findByRole("combobox", { name: "Chapter" });
    expect(field).toHaveValue("Second job");
    expect(value()).toBe("5");
    await user.click(field);
    expect(screen.getAllByRole("option")).toHaveLength(2);
    await user.click(screen.getByRole("option", { name: "First job" }));
    expect(value()).toBe("6");
    expect(onChange).toHaveBeenCalledWith("6");
  });

  it("is off when the aspect has no chapters, and names none it does not know", async () => {
    show({ onlyForAspect: "9" as EntityId, value: "99" as EntityId });

    const field = await screen.findByRole("combobox", { name: "Chapter" });
    expect(field).toBeDisabled();
    expect(value()).toBe("");
  });
});
