import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import type { StrataColumnsApi } from "#/core/infra/component/layout/strata-columns-context";
import { strataJumpTo } from "#/core/infra/component/layout/strata-jump-to";

function columns(slots = 2) {
  return {
    focusColumn: vi.fn(),
    slots: Array.from({ length: slots }),
  } as unknown as Pick<StrataColumnsApi, "focusColumn" | "slots"> & {
    focusColumn: ReturnType<typeof vi.fn>;
  };
}

describe("strataJumpTo", () => {
  let frames: FrameRequestCallback[] = [];

  beforeEach(() => {
    frames = [];
    vi.spyOn(window, "requestAnimationFrame").mockImplementation((cb) => {
      frames.push(cb);
      return frames.length;
    });
  });

  afterEach(() => {
    vi.restoreAllMocks();
    document.body.innerHTML = "";
  });

  function nextFrame() {
    const due = frames;
    frames = [];
    due.forEach((cb) => cb(0));
  }

  it("focuses a column", () => {
    const api = columns();

    strataJumpTo({ kind: "column", columnKey: "a" }, api);

    expect(api.focusColumn).toHaveBeenCalledWith("a");
  });

  it("waits for the column to come in, then focuses the section", () => {
    document.body.innerHTML = `
      <section data-strata-column data-strata-column-key="a" data-folded tabindex="-1" id="frame">
        <div data-strata-section="notes" tabindex="-1" id="notes"></div>
      </section>`;
    const section = document.getElementById("notes")!;
    section.scrollIntoView = vi.fn();
    const api = columns();

    strataJumpTo({ kind: "section", columnKey: "a", sectionId: "notes" }, api);
    expect(api.focusColumn).toHaveBeenCalledWith("a", false);
    expect(frames).toHaveLength(1);

    const frame = document.getElementById("frame")!;
    delete frame.dataset.folded;
    frame.dataset.focused = "true";
    nextFrame();

    expect(document.activeElement).toBe(section);
    expect(section.scrollIntoView).toHaveBeenCalledWith({ block: "start" });
  });

  it("focuses the column when the section is gone, and alone needs no mark", () => {
    document.body.innerHTML = `
      <section data-strata-column data-strata-column-key="a" tabindex="-1" id="frame"></section>`;

    strataJumpTo(
      { kind: "section", columnKey: "a", sectionId: "notes" },
      columns(1),
    );

    expect(document.activeElement?.id).toBe("frame");
  });

  it("gives up on an older jump when a newer one comes", () => {
    document.body.innerHTML = `
      <section data-strata-column data-strata-column-key="a" data-peek tabindex="-1" id="frame"></section>`;

    strataJumpTo(
      { kind: "section", columnKey: "a", sectionId: "notes" },
      columns(1),
    );
    strataJumpTo({ kind: "column", columnKey: "b" }, columns());
    delete document.getElementById("frame")!.dataset.peek;
    nextFrame();

    expect(document.activeElement).toBe(document.body);
  });
});
