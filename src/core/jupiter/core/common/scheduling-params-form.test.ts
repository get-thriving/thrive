import { Schedulability } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";
import { z } from "zod";

import {
  DEFAULT_SCHEDULING_EVENT_COUNT,
  DEFAULT_SCHEDULING_EVENT_DURATION_MINS,
} from "#/core/common/scheduling-params";
import {
  noSchedulingParamsUpdateArgs,
  schedulingParamsCreateArgs,
  SchedulingParamsFormFields,
  schedulingParamsUpdateArgs,
} from "#/core/common/scheduling-params-form";

const UNCHANGED = {
  schedulability: { should_change: false },
  scheduling_event_duration_mins: { should_change: false },
  scheduling_event_count: { should_change: false },
};

describe("scheduling params form", () => {
  it("reads what the block posts", () => {
    const form = z.object(SchedulingParamsFormFields);

    expect(
      form.parse({
        schedulability: "schedulable",
        schedulingEventDurationMins: "45",
        schedulingEventCount: "2",
      }),
    ).toEqual({
      schedulability: Schedulability.SCHEDULABLE,
      schedulingEventDurationMins: "45",
      schedulingEventCount: "2",
    });
    expect(form.parse({})).toEqual({});
    expect(() => form.parse({ schedulability: "sometimes" })).toThrow();
  });

  it("creates with what the form says", () => {
    expect(
      schedulingParamsCreateArgs({
        schedulability: Schedulability.SCHEDULABLE,
        schedulingEventDurationMins: "45",
        schedulingEventCount: "2",
      }),
    ).toEqual({
      schedulability: Schedulability.SCHEDULABLE,
      scheduling_event_duration_mins: 45,
      scheduling_event_count: 2,
    });
  });

  it("creates with the defaults for what the form leaves blank or garbled", () => {
    expect(
      schedulingParamsCreateArgs({
        schedulability: Schedulability.SCHEDULABLE,
        schedulingEventDurationMins: "",
        schedulingEventCount: "many",
      }),
    ).toEqual({
      schedulability: Schedulability.SCHEDULABLE,
      scheduling_event_duration_mins: DEFAULT_SCHEDULING_EVENT_DURATION_MINS,
      scheduling_event_count: DEFAULT_SCHEDULING_EVENT_COUNT,
    });
  });

  it("creates with no duration or count for what cannot be scheduled", () => {
    expect(
      schedulingParamsCreateArgs({
        schedulability: Schedulability.NOT_SCHEDULABLE,
        schedulingEventDurationMins: "45",
      }),
    ).toEqual({ schedulability: Schedulability.NOT_SCHEDULABLE });
  });

  it("changes nothing when the form does not carry the block", () => {
    expect(schedulingParamsUpdateArgs({})).toEqual(UNCHANGED);
    expect(noSchedulingParamsUpdateArgs()).toEqual(UNCHANGED);
  });

  it("clears the duration and count of what can no longer be scheduled", () => {
    expect(
      schedulingParamsUpdateArgs({
        schedulability: Schedulability.NOT_SCHEDULABLE,
      }),
    ).toEqual({
      schedulability: {
        should_change: true,
        value: Schedulability.NOT_SCHEDULABLE,
      },
      scheduling_event_duration_mins: { should_change: true, value: null },
      scheduling_event_count: { should_change: true, value: null },
    });
  });

  it("sets the duration and count, or their defaults", () => {
    expect(
      schedulingParamsUpdateArgs({
        schedulability: Schedulability.SCHEDULABLE,
        schedulingEventDurationMins: "90",
      }),
    ).toEqual({
      schedulability: {
        should_change: true,
        value: Schedulability.SCHEDULABLE,
      },
      scheduling_event_duration_mins: { should_change: true, value: 90 },
      scheduling_event_count: {
        should_change: true,
        value: DEFAULT_SCHEDULING_EVENT_COUNT,
      },
    });
  });
});
