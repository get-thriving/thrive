/**
 * Regenerating a habit's or chore's inbox tasks from the time plan view.
 *
 * Regen isn't a local edit: it can create, change or archive any of the tasks,
 * so once it's done the view reloads.
 */
import { useRevalidator } from "react-router";
import { useSnackbar } from "notistack";
import { useCallback } from "react";

import { postMutation } from "#/core/apps/time_plans/store/mutation";

export const REGEN_HABIT_ACTION =
  "/app/workspace/apps/time-plans/mutations/regen-habit";
export const REGEN_CHORE_ACTION =
  "/app/workspace/apps/time-plans/mutations/regen-chore";

export type RegenKind = "habit" | "chore";

const REGEN_ACTIONS: Record<RegenKind, string> = {
  habit: REGEN_HABIT_ACTION,
  chore: REGEN_CHORE_ACTION,
};

const COULD_NOT_REGEN = "Could not regenerate the tasks! Please try again!";

export interface RegenRunner {
  regen: (kind: RegenKind, refId: string) => Promise<void>;
}

export function useRegen(): RegenRunner {
  const { enqueueSnackbar } = useSnackbar();
  // The panel that asked is usually gone by the time this runs; the revalidator
  // belongs to the router, so it still reloads the view.
  const { revalidate } = useRevalidator();

  const regen = useCallback(
    async (kind: RegenKind, refId: string) => {
      const result = await postMutation<unknown>(REGEN_ACTIONS[kind], {
        refId,
      });
      if (result.theType === "some-error-no-data") {
        enqueueSnackbar(result.globalError ?? COULD_NOT_REGEN, {
          variant: "error",
          autoHideDuration: 4000,
        });
        return;
      }
      revalidate();
    },
    [enqueueSnackbar, revalidate],
  );

  return { regen };
}
