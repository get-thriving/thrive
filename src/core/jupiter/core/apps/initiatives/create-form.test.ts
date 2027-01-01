import { expect, it } from "vitest";

import {
  InitiativeCreateFormSchema,
  initiativeCreateArgs,
} from "#/core/apps/initiatives/create-form";

const args = (form: Record<string, string>) =>
  initiativeCreateArgs(
    InitiativeCreateFormSchema.parse({
      name: "Health",
      startDate: "2026-01",
      endDate: "2026-Q4",
      ...form,
    }),
  );

it("makes an initiative of what is filled in", () => {
  expect(
    args({ isKey: "on", aspect: "1", chapter: "2", goal: "3" }),
  ).toMatchObject({
    name: "Health",
    is_key: true,
    start_date: "2026-01",
    end_date: "2026-Q4",
    aspect_ref_id: "1",
    chapter_ref_id: "2",
    goal_ref_id: "3",
  });
});

it("leaves out what is not", () => {
  expect(args({ chapter: "", goal: "" })).toEqual({
    name: "Health",
    is_key: false,
    start_date: "2026-01",
    end_date: "2026-Q4",
    aspect_ref_id: undefined,
    chapter_ref_id: undefined,
    goal_ref_id: undefined,
  });
});
