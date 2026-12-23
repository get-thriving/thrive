import { describe, expect, it } from "vitest";

import type { SampleColumn, SampleScreen } from "~/components/sample-screen";
import { expectSoundScreen } from "~/testing/sample-screens";

// The file holds only types; what is checked here is the checker the screens'
// tests share, against screens that break each rule.
function aScreen(columns: SampleColumn[]): SampleScreen {
  return { id: "life", label: "Life", crumb: "Life", railIndex: 0, columns };
}

const LIST: SampleColumn = {
  kind: "list",
  units: 1,
  title: "List",
  groups: [{ label: "G", rows: [{ name: "a", marker: "circle" }] }],
};

const WEEK = {
  days: [{ label: "Mon", today: true }, { label: "Tue" }],
  firstHour: 8,
  hours: 4,
};

describe("a sample screen", () => {
  it("is sound when its views can draw all of it", () => {
    expect(() =>
      expectSoundScreen(
        aScreen([
          LIST,
          {
            kind: "calendar",
            units: 2,
            title: "Week",
            ...WEEK,
            events: [{ day: 1, start: 8, end: 12, name: "e", kind: "habit" }],
          },
        ]),
      ),
    ).not.toThrow();
  });

  it.each<[string, SampleColumn[]]>([
    ["two columns of one title", [LIST, LIST]],
    [
      "two rows of one name",
      [
        {
          ...LIST,
          groups: [
            {
              label: "G",
              rows: [
                { name: "a", marker: "circle" },
                { name: "a", marker: "circle" },
              ],
            },
          ],
        },
      ],
    ],
    [
      "a streak of something other than days",
      [
        {
          ...LIST,
          groups: [
            {
              label: "G",
              rows: [{ name: "a", marker: "circle", streak: "xo" }],
            },
          ],
        },
      ],
    ],
    [
      "an event past the hours shown",
      [
        {
          kind: "calendar",
          units: 1,
          title: "Week",
          ...WEEK,
          events: [{ day: 0, start: 11, end: 13, name: "e", kind: "chore" }],
        },
      ],
    ],
    [
      "an event on a day not shown",
      [
        {
          kind: "calendar",
          units: 1,
          title: "Week",
          ...WEEK,
          events: [{ day: 2, start: 8, end: 9, name: "e", kind: "chore" }],
        },
      ],
    ],
    [
      "an option picked that is not there",
      [
        {
          kind: "details",
          units: 1,
          title: "Details",
          name: "n",
          meta: "m",
          properties: [
            {
              label: "Status",
              kind: "options",
              options: ["a", "b"],
              active: 2,
            },
          ],
          sectionTitle: "s",
          rows: [],
        },
      ],
    ],
    [
      "more than all of something done",
      [
        {
          kind: "details",
          units: 1,
          title: "Details",
          name: "n",
          meta: "m",
          properties: [
            { label: "Done", kind: "progress", percent: 120, value: "6/5" },
          ],
          sectionTitle: "s",
          rows: [],
        },
      ],
    ],
  ])("is not sound with %s", (_what, columns) => {
    expect(() => expectSoundScreen(aScreen(columns))).toThrow();
  });

  it("is not sound with a rail place the rail does not have", () => {
    expect(() =>
      expectSoundScreen({ ...aScreen([LIST]), railIndex: 6 }),
    ).toThrow();
  });
});
