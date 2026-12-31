// Checks on the data of a sample screen, for the test of each file that holds
// one (ADR 0027). The views key what they draw by its name or label, so two of
// a kind side by side would be drawn as one; and a figure the page can't draw,
// as an event outside its week, is a mistake in the data.
import { expect } from "vitest";

import type {
  SampleCalendar,
  SampleGroup,
  SampleRow,
  SampleScreen,
} from "~/components/sample-screen";

function expectUnique(what: string, names: Array<string | number>) {
  const repeated = names.filter((name, index) => names.indexOf(name) !== index);
  expect(repeated, `${what} named more than once`).toEqual([]);
}

function expectPercent(where: string, percent: number | undefined) {
  if (percent !== undefined) {
    expect(percent, where).toBeGreaterThanOrEqual(0);
    expect(percent, where).toBeLessThanOrEqual(100);
  }
}

function expectSoundRows(where: string, rows: SampleRow[]) {
  expectUnique(
    `${where}: rows`,
    rows.map((row) => row.name),
  );
  for (const row of rows) {
    if (row.streak !== undefined) {
      expect(row.streak, `${where}: ${row.name}`).toMatch(/^[x.-]+$/u);
    }
    expect(row.indent ?? 0, `${where}: ${row.name}`).toBeGreaterThanOrEqual(0);
  }
}

function expectSoundGroups(where: string, groups: SampleGroup[]) {
  expectUnique(
    `${where}: groups`,
    groups.map((group) => group.label),
  );
  for (const group of groups) {
    expectSoundRows(`${where} › ${group.label}`, group.rows);
  }
}

function expectSoundCalendar(where: string, calendar: SampleCalendar) {
  const { days, firstHour, hours, events } = calendar;
  expectUnique(
    `${where}: days`,
    days.map((day) => day.label),
  );
  expect(days.filter((day) => day.today).length, where).toBeLessThanOrEqual(1);
  expect(hours, where).toBeGreaterThan(0);
  for (const event of events) {
    const what = `${where}: ${event.name}`;
    expect(Number.isInteger(event.day), what).toBe(true);
    expect(event.day, what).toBeGreaterThanOrEqual(0);
    expect(event.day, what).toBeLessThan(days.length);
    expect(event.start, what).toBeGreaterThanOrEqual(firstHour);
    expect(event.end, what).toBeGreaterThan(event.start);
    expect(event.end, what).toBeLessThanOrEqual(firstHour + hours);
  }
  days.forEach((day, index) =>
    expectUnique(
      `${where} › ${day.label}: events`,
      events.filter((event) => event.day === index).map((event) => event.name),
    ),
  );
}

/** Checks that a sample screen holds only what its views can draw. */
export function expectSoundScreen(screen: SampleScreen) {
  expect(screen.label).not.toBe("");
  expect(screen.crumb).not.toBe("");
  expect([0, 1, 2, 3, 4, 5]).toContain(screen.railIndex);
  expect(screen.columns.length).toBeGreaterThan(0);
  expectUnique(
    `${screen.id}: columns`,
    screen.columns.map((column) => column.title),
  );
  expect(
    screen.columns.filter((column) => column.focused).length,
    `${screen.id}: focused columns`,
  ).toBeLessThanOrEqual(1);

  for (const column of screen.columns) {
    const where = `${screen.id} › ${column.title}`;
    expect(column.units, where).toBeGreaterThan(0);
    switch (column.kind) {
      case "list":
        expectSoundGroups(where, column.groups);
        break;
      case "calendar":
        expectSoundCalendar(where, column);
        break;
      case "timeplan":
        expectUnique(
          `${where}: stats`,
          column.stats.map((stat) => stat.label),
        );
        column.stats.forEach((stat) =>
          expectPercent(`${where}: ${stat.label}`, stat.percent),
        );
        expectSoundGroups(where, column.tasks);
        expectSoundCalendar(where, column.calendar);
        break;
      case "entry":
        expectUnique(
          `${where}: questions`,
          column.answers.map((answer) => answer.question),
        );
        break;
      case "details":
        expectUnique(
          `${where}: properties`,
          column.properties.map((property) => property.label),
        );
        for (const property of column.properties) {
          const what = `${where}: ${property.label}`;
          if (property.kind === "options") {
            expectUnique(what, property.options);
            expect(property.active, what).toBeGreaterThanOrEqual(0);
            expect(property.active, what).toBeLessThan(property.options.length);
          }
          if (property.kind === "progress") {
            expectPercent(what, property.percent);
          }
        }
        expectSoundRows(where, column.rows);
        break;
    }
  }
}
