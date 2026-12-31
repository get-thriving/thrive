import {
  TimePlanActivityFeasability,
  TimePlanActivityKind,
} from "@jupiter/webapi-client";
import type { ActionFunctionArgs } from "react-router";
import { z } from "zod";
import { parseForm } from "zodix";

import { noErrorSomeData } from "#/core/infra/action-result";
import { handleActionApiError } from "#/core/infra/errors.server";
import { getLoggedInApiClient } from "#/core/infra/api-clients.server";

// Changes what a time plan activity asks for, or how much it's needed: the
// activity view's rows post here, each with its one field (ADR 0029).
const UpdateActivityFormSchema = z.object({
  refId: z.string(),
  kind: z.nativeEnum(TimePlanActivityKind).optional(),
  feasability: z.nativeEnum(TimePlanActivityFeasability).optional(),
});

export async function action({ request }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const form = await parseForm(request, UpdateActivityFormSchema);

  try {
    const result = await apiClient.timePlans.timePlanActivityUpdate({
      ref_id: form.refId,
      kind:
        form.kind === undefined
          ? { should_change: false }
          : { should_change: true, value: form.kind },
      feasability:
        form.feasability === undefined
          ? { should_change: false }
          : { should_change: true, value: form.feasability },
    });

    return noErrorSomeData({
      updated_time_plan_activity: result.updated_time_plan_activity,
    });
  } catch (error) {
    return handleActionApiError(error);
  }
}
