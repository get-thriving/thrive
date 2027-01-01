import type { ADate } from "@jupiter/webapi-client";
import { NamedEntityTag } from "@jupiter/webapi-client";

import type { InitiativeSubjectLink } from "#/core/apps/initiatives/sub/measure/subject";
import type { InitiativeSubjectFacts } from "#/core/apps/initiatives/sub/measure/subject-facts";
import {
  bigPlanFacts,
  choreFacts,
  habitFacts,
  metricFacts,
  smartListFacts,
} from "#/core/apps/initiatives/sub/measure/subject-facts";
import type { getLoggedInApiClient } from "#/core/infra/api-clients.server";

type LoggedInApiClient = Awaited<ReturnType<typeof getLoggedInApiClient>>;

/** Load what there is to know about something, for an initiative that starts on a day. */
export async function loadSubjectFacts(
  apiClient: LoggedInApiClient,
  subject: InitiativeSubjectLink,
  start: ADate,
): Promise<InitiativeSubjectFacts> {
  const args = { ref_id: subject.refId, allow_archived: false };
  switch (subject.tag) {
    case NamedEntityTag.METRIC: {
      const result = await apiClient.metrics.metricLoad(args);
      return metricFacts(result.metric, result.metric_entries, start);
    }
    case NamedEntityTag.SMART_LIST: {
      const result = await apiClient.smartLists.smartListLoad(args);
      return smartListFacts(result.smart_list, result.smart_list_items);
    }
    case NamedEntityTag.BIG_PLAN:
      return bigPlanFacts(
        (await apiClient.bigPlans.bigPlanLoad(args)).big_plan,
      );
    case NamedEntityTag.HABIT:
      return habitFacts((await apiClient.habits.habitLoad(args)).habit);
    case NamedEntityTag.CHORE:
      return choreFacts((await apiClient.chores.choreLoad(args)).chore);
  }
}
