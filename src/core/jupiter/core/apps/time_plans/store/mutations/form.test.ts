import type { RecurringTaskGenParams } from "@jupiter/webapi-client";
import {
  Difficulty,
  Eisen,
  RecurringTaskPeriod,
  Schedulability,
} from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  editorFormFields,
  lifePlanAssociationFromForm,
  lifePlanAssociationPatch,
  lifePlanAssociationToFormFields,
  nullableIntFromForm,
  recurringTaskGenParamsFromForm,
  recurringTaskGenParamsPatch,
  recurringTaskGenParamsToFormFields,
  refIdsFromForm,
  schedulingParamsFromForm,
  schedulingParamsPatch,
  schedulingParamsToFormFields,
} from "#/core/apps/time_plans/store/mutations/form";
import {
  DEFAULT_SCHEDULING_EVENT_COUNT,
  DEFAULT_SCHEDULING_EVENT_DURATION_MINS,
} from "#/core/common/scheduling-params";

function fields(values: Record<string, string>, prefix = "") {
  const formData = new FormData();
  for (const [name, value] of Object.entries(values)) {
    formData.set(name, value);
  }
  return editorFormFields(formData, prefix);
}

describe("reading an editor's fields", () => {
  it("reads the fields under the editor's prefix", () => {
    const field = fields({ habitName: "Run", name: "Other" }, "habit");

    expect(field("name")).toBe("Run");
    expect(field("missing")).toBeNull();
    expect(fields({ name: "Other" })("name")).toBe("Other");
  });

  it("reads numbers, where blank or junk is none", () => {
    expect(nullableIntFromForm("12")).toBe(12);
    expect(nullableIntFromForm("")).toBeNull();
    expect(nullableIntFromForm(null)).toBeNull();
    expect(nullableIntFromForm("twelve")).toBeNull();
  });

  it("reads ref ids joined with commas", () => {
    expect(refIdsFromForm("1, 2,,3 ")).toEqual(["1", "2", "3"]);
    expect(refIdsFromForm("")).toEqual([]);
    expect(refIdsFromForm(null)).toEqual([]);
  });
});

describe("the life plan association", () => {
  it("reads the aspect, chapter and goal, blank ones as none", () => {
    const association = lifePlanAssociationFromForm(
      fields({ aspect: "1", chapter: "", goal: "3" }),
    );

    expect(association).toEqual({
      aspectRefId: "1",
      chapterRefId: null,
      goalRefId: "3",
    });
    expect(lifePlanAssociationToFormFields(association)).toEqual({
      aspect: "1",
      chapter: "",
      goal: "3",
    });
    expect(lifePlanAssociationPatch(association)).toEqual({
      aspect_ref_id: "1",
      chapter_ref_id: null,
      goal_ref_id: "3",
    });
  });

  it("changes nothing without an aspect", () => {
    const association = lifePlanAssociationFromForm(fields({ goal: "3" }));

    expect(association).toBeNull();
    expect(lifePlanAssociationToFormFields(null)).toEqual({});
    expect(lifePlanAssociationPatch(null)).toEqual({});
  });
});

describe("the gen params", () => {
  it("reads them, round trips them, and patches the rest in", () => {
    const edit = recurringTaskGenParamsFromForm(
      fields({
        eisen: Eisen.IMPORTANT,
        difficulty: Difficulty.HARD,
        actionableFromDay: "2",
        actionableFromMonth: "",
        dueAtDay: "5",
        dueAtMonth: "6",
        skipRule: "",
      }),
    );

    expect(edit).toEqual({
      eisen: Eisen.IMPORTANT,
      difficulty: Difficulty.HARD,
      actionableFromDay: 2,
      actionableFromMonth: null,
      dueAtDay: 5,
      dueAtMonth: 6,
      skipRule: null,
    });
    expect(
      recurringTaskGenParamsFromForm(
        fields(recurringTaskGenParamsToFormFields(edit)),
      ),
    ).toEqual(edit);

    const current: RecurringTaskGenParams = {
      period: RecurringTaskPeriod.WEEKLY,
      eisen: Eisen.REGULAR,
      difficulty: Difficulty.EASY,
      skip_rule: "odd",
    };
    expect(recurringTaskGenParamsPatch(current, edit)).toEqual({
      period: RecurringTaskPeriod.WEEKLY,
      eisen: Eisen.IMPORTANT,
      difficulty: Difficulty.HARD,
      actionable_from_day: 2,
      actionable_from_month: null,
      due_at_day: 5,
      due_at_month: 6,
      skip_rule: null,
    });
  });

  it("refuses an eisen or difficulty it does not know", () => {
    expect(() =>
      recurringTaskGenParamsFromForm(
        fields({ eisen: "whenever", difficulty: Difficulty.EASY }),
      ),
    ).toThrow();
  });
});

describe("the scheduling params", () => {
  it("reads blank fields of something schedulable as the defaults", () => {
    expect(schedulingParamsFromForm(fields({}))).toEqual({
      schedulability: Schedulability.SCHEDULABLE,
      eventDurationMins: DEFAULT_SCHEDULING_EVENT_DURATION_MINS,
      eventCount: DEFAULT_SCHEDULING_EVENT_COUNT,
    });
  });

  it("reads what was picked, and round trips it", () => {
    const edit = schedulingParamsFromForm(
      fields({
        schedulability: Schedulability.SCHEDULABLE,
        schedulingEventDurationMins: "45",
        schedulingEventCount: "3",
      }),
    );

    expect(edit).toEqual({
      schedulability: Schedulability.SCHEDULABLE,
      eventDurationMins: 45,
      eventCount: 3,
    });
    expect(
      schedulingParamsFromForm(fields(schedulingParamsToFormFields(edit))),
    ).toEqual(edit);
    expect(schedulingParamsPatch(edit)).toEqual({
      schedulability: Schedulability.SCHEDULABLE,
      event_duration_mins: 45,
      event_count: 3,
    });
  });

  it("drops the duration and count of something not schedulable", () => {
    const edit = schedulingParamsFromForm(
      fields({
        schedulability: Schedulability.NOT_SCHEDULABLE,
        schedulingEventDurationMins: "45",
      }),
    );

    expect(edit).toEqual({
      schedulability: Schedulability.NOT_SCHEDULABLE,
      eventDurationMins: null,
      eventCount: null,
    });
    expect(schedulingParamsToFormFields(edit)).toEqual({
      schedulability: Schedulability.NOT_SCHEDULABLE,
      schedulingEventDurationMins: "",
      schedulingEventCount: "",
    });
  });
});
