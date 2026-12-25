import {
  Difficulty,
  Schedulability,
  type SchedulingParams,
} from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { SchedulingParamsBlock } from "#/core/common/component/scheduling-params-block";
import { aFieldError } from "#/core/infra/action-result";
import { renderWithProviders } from "#/core/testing/render";

function input(name: string): HTMLInputElement | null {
  return document.querySelector<HTMLInputElement>(`input[name='${name}']`);
}

describe("SchedulingParamsBlock", () => {
  it("is schedulable by default, for as long as the difficulty says, once", async () => {
    renderWithProviders(
      <SchedulingParamsBlock inputsEnabled difficulty={Difficulty.HARD} />,
    );

    expect(
      await screen.findByRole("button", { name: "Schedulable" }),
    ).toHaveAttribute("aria-pressed", "true");
    expect(input("schedulability")!.value).toBe(Schedulability.SCHEDULABLE);
    expect(input("schedulingEventDurationMins")!.value).toBe("60");
    expect(input("schedulingEventCount")!.value).toBe("1");
  });

  it("follows the difficulty until a length is picked", async () => {
    const { user } = renderWithProviders(
      <SchedulingParamsBlock inputsEnabled difficulty={Difficulty.EASY} />,
    );

    expect(
      (await screen.findByRole("button", { name: "15m" })).className,
    ).toContain("contained");
    await user.click(screen.getByRole("button", { name: "30m" }));
    expect(input("schedulingEventDurationMins")!.value).toBe("30");
  });

  it("keeps what was stored, under the names and errors of a prefix", async () => {
    const params: SchedulingParams = {
      schedulability: Schedulability.SCHEDULABLE,
      event_duration_mins: 45,
      event_count: 3,
    };
    const { user } = renderWithProviders(
      <SchedulingParamsBlock
        inputsEnabled
        namePrefix="catchUp"
        fieldsPrefix="catch_up"
        schedulingParams={params}
        difficulty={Difficulty.HARD}
        actionData={aFieldError("/catch_up_scheduling_event_count", "Too many")}
      />,
    );

    expect(await screen.findByText("Too many")).toBeTruthy();
    expect(input("catchUpSchedulingEventDurationMins")!.value).toBe("45");
    const count = input("catchUpSchedulingEventCount")!;
    expect(count.value).toBe("3");
    await user.clear(count);
    await user.type(count, "4");
    expect(count.value).toBe("4");
  });

  it("asks nothing more of what is never scheduled", async () => {
    const { user } = renderWithProviders(
      <SchedulingParamsBlock inputsEnabled />,
    );

    await user.click(
      await screen.findByRole("button", { name: "Not Schedulable" }),
    );
    expect(input("schedulability")!.value).toBe(Schedulability.NOT_SCHEDULABLE);
    expect(input("schedulingEventDurationMins")).toBeNull();
    expect(input("schedulingEventCount")).toBeNull();
    // Picking it again keeps it.
    await user.click(screen.getByRole("button", { name: "Not Schedulable" }));
    expect(input("schedulability")!.value).toBe(Schedulability.NOT_SCHEDULABLE);
  });

  it("says what it shows after each change, for an editor that saves as it goes", async () => {
    const onChange = vi.fn();
    const { user } = renderWithProviders(
      <SchedulingParamsBlock
        inputsEnabled
        schedulingParams={{
          schedulability: Schedulability.SCHEDULABLE,
          event_duration_mins: 45,
          event_count: 2,
        }}
        onChange={onChange}
      />,
    );

    await user.click(await screen.findByRole("button", { name: "30m" }));
    expect(onChange).toHaveBeenLastCalledWith({
      schedulability: Schedulability.SCHEDULABLE,
      eventDurationMins: 30,
      eventCount: 2,
    });

    const count = input("schedulingEventCount")!;
    await user.clear(count);
    await user.type(count, "3");
    await user.tab();
    expect(onChange).toHaveBeenLastCalledWith({
      schedulability: Schedulability.SCHEDULABLE,
      eventDurationMins: 30,
      eventCount: 3,
    });

    await user.click(screen.getByRole("button", { name: "Not Schedulable" }));
    expect(onChange).toHaveBeenLastCalledWith({
      schedulability: Schedulability.NOT_SCHEDULABLE,
      eventDurationMins: 30,
      eventCount: 3,
    });
  });
});
