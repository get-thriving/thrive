/** What the initiative creation form posts, and the create args it makes. */
import type { InitiativeCreateArgs } from "@jupiter/webapi-client";
import { z } from "zod";

import { CheckboxAsBoolean } from "#/core/infra/form-checkbox";

export const InitiativeCreateFormSchema = z.object({
  intent: z.string().optional(),
  name: z.string(),
  isKey: CheckboxAsBoolean,
  startDate: z.string(),
  endDate: z.string(),
  aspect: z.string().optional(),
  chapter: z.string().optional(),
  goal: z.string().optional(),
});

export type InitiativeCreateFormValues = z.infer<
  typeof InitiativeCreateFormSchema
>;

export function initiativeCreateArgs(
  form: InitiativeCreateFormValues,
): InitiativeCreateArgs {
  return {
    name: form.name,
    is_key: form.isKey,
    start_date: form.startDate,
    end_date: form.endDate,
    aspect_ref_id: form.aspect || undefined,
    chapter_ref_id: form.chapter || undefined,
    goal_ref_id: form.goal || undefined,
  };
}
