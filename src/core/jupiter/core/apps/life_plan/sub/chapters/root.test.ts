import type {
  ADate,
  AspectSummary,
  ChapterSummary,
  MilestoneSummary,
  PartialDate,
} from "@jupiter/webapi-client";
import { DateTime } from "luxon";
import { describe, expect, it } from "vitest";

import {
  findActiveChapterForSuggestions,
  findActiveChaptersForSuggestions,
  resolveChapterForSuggestions,
  resolveChaptersForSuggestions,
  sortChaptersNaturally,
} from "#/core/apps/life_plan/sub/chapters/root";

const BIRTHDAY = DateTime.fromISO("1990-11-03") as DateTime<true>;
const TODAY = DateTime.fromISO("2026-06-15") as DateTime<true>;
const MILESTONES = [
  { ref_id: "7", date: "2028-01-10" as ADate } as MilestoneSummary,
];

function chapter(
  name: string,
  start: string,
  end: string,
  aspect?: string,
): ChapterSummary {
  return {
    name,
    start_date: start as PartialDate,
    end_date: end as PartialDate,
    aspect_ref_id: aspect,
  } as ChapterSummary;
}

const UNI = chapter("University", "absolute-year 2009", "absolute-year 2013");
const NOW = chapter("Now", "absolute-year-month 2025 1", "milestone 7");
const LATER = chapter("Later", "milestone 7", "end");
const BROKEN = chapter("Broken", "milestone 99", "end");

describe("chapters", () => {
  it("sorts by aspect name, then by when they start", () => {
    const aspects = [
      { ref_id: "w", name: "Work" },
      { ref_id: "h", name: "Health" },
    ] as AspectSummary[];
    const chapters = [
      chapter("job 2", "absolute-year 2020", "end", "w"),
      chapter("job 1", "absolute-year 2012", "end", "w"),
      chapter("run", "absolute-year 2015", "end", "h"),
    ];

    expect(
      sortChaptersNaturally(BIRTHDAY, TODAY, chapters, [], aspects).map(
        (it) => it.name,
      ),
    ).toEqual(["run", "job 1", "job 2"]);
  });

  it("sorts chapters with no aspect by when they start", () => {
    expect(
      sortChaptersNaturally(
        BIRTHDAY,
        TODAY,
        [LATER, UNI, NOW],
        MILESTONES,
        [],
      ).map((it) => it.name),
    ).toEqual(["University", "Now", "Later"]);
  });

  it("gives a chapter the dates of the middle of its ends", () => {
    expect(
      resolveChapterForSuggestions(NOW, BIRTHDAY, TODAY, MILESTONES),
    ).toEqual({
      name: "Now",
      start_date: "2025-01-15",
      end_date: "2028-01-10",
    });
  });

  it("leaves out the chapters whose dates it cannot work out", () => {
    expect(
      resolveChaptersForSuggestions(
        [UNI, BROKEN, LATER],
        BIRTHDAY,
        TODAY,
        MILESTONES,
      ).map((it) => it.name),
    ).toEqual(["University", "Later"]);
  });

  it("finds the chapters the user is in today", () => {
    const chapters = [BROKEN, UNI, NOW, LATER];

    expect(
      findActiveChapterForSuggestions(chapters, BIRTHDAY, TODAY, MILESTONES)
        ?.name,
    ).toBe("Now");
    expect(
      findActiveChaptersForSuggestions(
        chapters,
        BIRTHDAY,
        TODAY,
        MILESTONES,
      ).map((it) => it.name),
    ).toEqual(["Now"]);
    expect(
      findActiveChapterForSuggestions([UNI], BIRTHDAY, TODAY, MILESTONES),
    ).toBeNull();
  });

  it("finds none on a day it cannot read", () => {
    expect(
      findActiveChaptersForSuggestions(
        [NOW],
        BIRTHDAY,
        DateTime.invalid("no day") as unknown as DateTime<true>,
        MILESTONES,
      ),
    ).toEqual([]);
  });
});
