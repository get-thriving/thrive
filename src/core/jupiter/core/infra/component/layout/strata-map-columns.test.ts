import { afterEach, describe, expect, it } from "vitest";

import {
  strataColumnFrame,
  strataColumnSections,
  strataMapColumns,
} from "#/core/infra/component/layout/strata-map-columns";
import type { StrataPlacedSlot } from "#/core/infra/strata/strata-layout-for";

describe("the map of the columns", () => {
  afterEach(() => {
    document.body.innerHTML = "";
  });

  it("finds a column's frame by its key", () => {
    document.body.innerHTML = `
      <section data-strata-column data-strata-column-key="a" id="a"></section>
      <section data-strata-column data-strata-column-key="b" id="b"></section>`;

    expect(strataColumnFrame("b")?.id).toBe("b");
    expect(strataColumnFrame("c")).toBeNull();
  });

  it("lists the sections a key can focus, not split or nested ones", () => {
    document.body.innerHTML = `
      <section data-strata-column id="frame">
        <div data-strata-section="notes" tabindex="-1" id="notes"></div>
        <div data-strata-section="gone" data-strata-section-split tabindex="-1"></div>
        <div data-strata-section="untabbable"></div>
        <section data-strata-column><div data-strata-section="inner" tabindex="-1"></div></section>
      </section>
      <section data-strata-column data-strata-split id="split">
        <div data-strata-section="only" tabindex="-1"></div>
      </section>`;

    expect(
      strataColumnSections(document.getElementById("frame")!).map(
        (it) => it.id,
      ),
    ).toEqual(["notes"]);
    expect(strataColumnSections(document.getElementById("split")!)).toEqual([]);
  });

  it("shows each open column on the page with its sections", () => {
    document.body.innerHTML = `
      <section data-strata-column data-strata-column-key="a" data-strata-column-label="Habits">
        <div data-strata-section="notes" data-strata-section-title="Notes" tabindex="-1"></div>
        <div id="raw" tabindex="-1" data-strata-section></div>
      </section>`;
    const slot = (key: string) =>
      ({
        key,
        subject: 0,
        focused: true,
        state: "open",
      }) as unknown as StrataPlacedSlot;

    expect(strataMapColumns([slot("a"), slot("gone")])).toEqual([
      {
        key: "a",
        label: "Habits",
        subject: 0,
        focused: true,
        state: "open",
        sections: [
          { id: "notes", title: "Notes" },
          { id: "", title: "raw" },
        ],
      },
    ]);
  });
});
