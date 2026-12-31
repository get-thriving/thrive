import { describe, expect, it } from "vitest";

import type { ActionDesc } from "#/core/infra/component/section-actions";
import { sectionActionsForForm } from "#/core/infra/component/section-actions-for-form";

describe("sectionActionsForForm", () => {
  it("has the actions that name no form submit this one", () => {
    const actions = [
      { kind: "action-single", text: "Save", value: "save" },
      { kind: "action-single", text: "Other", value: "o", form: "other" },
      {
        kind: "action-multiple",
        actions: [
          { kind: "action-single", text: "A", value: "a" },
          { kind: "action-single", text: "B", value: "b", form: "other" },
        ],
      },
      { kind: "nav-single", text: "Go", link: "/x" },
    ] as unknown as ActionDesc[];

    const forForm = sectionActionsForForm(
      actions,
      "section-form",
    ) as unknown as Array<Record<string, unknown>>;

    expect(forForm[0].form).toBe("section-form");
    expect(forForm[1].form).toBe("other");
    expect(
      (forForm[2].actions as Array<{ form: string }>).map((it) => it.form),
    ).toEqual(["section-form", "other"]);
    expect(forForm[3]).toBe(actions[3]);
    expect((actions[0] as unknown as { form?: string }).form).toBeUndefined();
  });
});
