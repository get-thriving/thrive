import { act, fireEvent, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import {
  OverlappingEventsPeekPanel,
  useOverlappingEventsPeek,
} from "#/core/apps/calendar/component/overlapping-events-peek";
import { renderWithProviders } from "#/core/testing/render";

function Peeked(props: { enabled?: boolean }) {
  const peek = useOverlappingEventsPeek({ enabled: props.enabled ?? true });
  return (
    <div>
      <div data-testid="event" {...peek.triggerProps}>
        Dentist
      </div>
      <div data-testid="elsewhere">Elsewhere</div>
      <OverlappingEventsPeekPanel
        peek={peek}
        title="2 events at 10:00"
        subtitle="Mon 15 Jun"
      >
        <span>Dentist, then Yoga</span>
      </OverlappingEventsPeekPanel>
    </div>
  );
}

function show(enabled?: boolean) {
  renderWithProviders(<Peeked enabled={enabled} />);
  return screen.getByTestId("event");
}

function isOpen(): boolean {
  return screen.queryByText("2 events at 10:00") !== null;
}

describe("useOverlappingEventsPeek", () => {
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout"] });
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("opens on a long enough hover, and closes a while after it ends", async () => {
    const event = show();

    fireEvent.mouseEnter(event);
    act(() => vi.advanceTimersByTime(600));
    expect(isOpen()).toBe(false);
    act(() => vi.advanceTimersByTime(100));
    expect(isOpen()).toBe(true);
    expect(screen.getByText("Mon 15 Jun")).toBeTruthy();
    expect(screen.getByText("Dentist, then Yoga")).toBeTruthy();

    fireEvent.mouseLeave(event);
    act(() => vi.advanceTimersByTime(299));
    expect(isOpen()).toBe(true);
    act(() => vi.advanceTimersByTime(1));
    expect(isOpen()).toBe(false);
  });

  it("does not open on a hover too short", () => {
    const event = show();

    fireEvent.mouseEnter(event);
    act(() => vi.advanceTimersByTime(300));
    fireEvent.mouseLeave(event);
    act(() => vi.advanceTimersByTime(2000));

    expect(isOpen()).toBe(false);
  });

  it("stays open while the mouse moves onto the panel", () => {
    const event = show();

    fireEvent.mouseEnter(event);
    act(() => vi.advanceTimersByTime(700));
    fireEvent.mouseLeave(event);
    fireEvent.mouseEnter(screen.getByText("2 events at 10:00"));
    act(() => vi.advanceTimersByTime(2000));

    expect(isOpen()).toBe(true);
  });

  it("opens on a right click and stays until dismissed", () => {
    const event = show();

    fireEvent.contextMenu(event);
    expect(isOpen()).toBe(true);
    fireEvent.mouseLeave(event);
    act(() => vi.advanceTimersByTime(2000));
    expect(isOpen()).toBe(true);

    fireEvent.click(screen.getByRole("button", { name: "Close" }));
    expect(isOpen()).toBe(false);
  });

  it("closes on Escape, or on a click away", () => {
    const event = show();

    fireEvent.contextMenu(event);
    fireEvent.keyDown(document, { key: "Escape" });
    expect(isOpen()).toBe(false);

    fireEvent.contextMenu(event);
    // A click away counts only once the panel is up.
    act(() => vi.advanceTimersByTime(0));
    fireEvent.mouseDown(screen.getByTestId("elsewhere"));
    expect(isOpen()).toBe(false);
  });

  it("does not open when it is off", () => {
    const event = show(false);

    fireEvent.contextMenu(event);
    fireEvent.mouseEnter(event);
    act(() => vi.advanceTimersByTime(2000));

    expect(isOpen()).toBe(false);
  });
});
