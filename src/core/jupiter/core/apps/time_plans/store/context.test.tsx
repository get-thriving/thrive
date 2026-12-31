import type { TimePlanActivity } from "@jupiter/webapi-client";
import { act, render, screen } from "@testing-library/react";
import type { ReactNode } from "react";
import { useEffect } from "react";
import { describe, expect, it } from "vitest";

import {
  TimePlanStoreProvider,
  useTimePlanStore,
} from "#/core/apps/time_plans/store/context";
import type { TimePlanStoreSources } from "#/core/apps/time_plans/store/store";
import { anActivity } from "#/core/apps/time_plans/testing/activity";

let store: ReturnType<typeof useTimePlanStore>;

function Activities() {
  const value = useTimePlanStore();
  useEffect(() => {
    store = value;
  }, [value]);
  const names = Object.values(value.entities.activities)
    .map((activity) => activity.name)
    .sort();
  return (
    <span>
      {names.join(", ") || "none"} ({value.pendingMutations} pending)
    </span>
  );
}

function provided(sources: TimePlanStoreSources): ReactNode {
  return (
    <TimePlanStoreProvider sources={sources}>
      <Activities />
    </TimePlanStoreProvider>
  );
}

function renamed(activity: TimePlanActivity, name: string): TimePlanActivity {
  return { ...activity, name: name as TimePlanActivity["name"] };
}

const READ = anActivity("1", "TodoTask:std:3", { name: "Read" as never });
const RUN = anActivity("2", "Habit:std:4", { name: "Run" as never });

describe("TimePlanStoreProvider", () => {
  it("holds what the loaders gave it, and follows them when they load again", () => {
    const { rerender } = render(provided({ plan: { activities: [READ] } }));
    expect(screen.getByText("Read (0 pending)")).toBeTruthy();

    rerender(provided({ plan: { activities: [READ, RUN] } }));
    expect(screen.getByText("Read, Run (0 pending)")).toBeTruthy();

    rerender(provided({}));
    expect(screen.getByText("none (0 pending)")).toBeTruthy();
  });

  it("shows an edit at once, keeping it once confirmed or dropping it when refused", () => {
    render(provided({ plan: { activities: [READ] } }));

    act(() =>
      store.enqueueMutation({
        id: "m1",
        applyOptimistic: (entities) => ({
          ...entities,
          activities: { ...entities.activities, "1": renamed(READ, "Reread") },
        }),
      }),
    );
    expect(screen.getByText("Reread (1 pending)")).toBeTruthy();
    act(() =>
      store.resolveMutation(
        "m1",
        { activities: [renamed(READ, "Reread")] },
        "plan",
      ),
    );
    expect(screen.getByText("Reread (0 pending)")).toBeTruthy();

    act(() =>
      store.enqueueMutation({
        id: "m2",
        applyOptimistic: (entities) => ({ ...entities, activities: {} }),
      }),
    );
    expect(screen.getByText("none (1 pending)")).toBeTruthy();
    act(() => store.rejectMutation("m2"));
    expect(screen.getByText("Reread (0 pending)")).toBeTruthy();
  });
});

describe("useTimePlanStore", () => {
  it("needs a provider", () => {
    function Bare() {
      useTimePlanStore();
      return null;
    }
    expect(() => render(<Bare />)).toThrow(/TimePlanStoreProvider/u);
  });
});
