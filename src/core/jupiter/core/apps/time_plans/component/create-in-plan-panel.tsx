/**
 * The panel of a page that makes something from a time plan: a todo, a
 * habit, a chore, a big plan or a big plan's task. It runs the form's
 * "Create" and "Create & Another" through the plan's store, and puts up a
 * fresh form after each "Create & Another".
 */
import { Fragment, type ReactNode, useContext } from "react";
import { useNavigation, useParams, useSearchParams } from "react-router";

import { useTimePlanCreateIntents } from "#/core/apps/time_plans/store/create-intents";
import type { TimePlanMutation } from "#/core/apps/time_plans/store/mutation";
import type {
  CreateInTimePlanArgs,
  CreatedInTimePlan,
} from "#/core/apps/time_plans/store/mutations/create-entities";
import { withTimePlanView } from "#/core/apps/time_plans/view-mode";
import type { SomeErrorNoData } from "#/core/infra/action-result";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import {
  type TopLevelInfo,
  TopLevelInfoContext,
} from "#/core/infra/top-level-context";

/** What the panel hands its form. */
export interface CreateInPlanForm {
  topLevelInfo: TopLevelInfo;
  inputsEnabled: boolean;
  actionResult: SomeErrorNoData | undefined;
}

interface CreateInPlanPanelProps<Result extends CreatedInTimePlan> {
  // The page's own part of the address, as `new-habit`.
  page: string;
  mutation: TimePlanMutation<CreateInTimePlanArgs, Result>;
  // Fields the form doesn't have, like the big plan a task is for.
  extraFields?: Record<string, string>;
  // The activity the page was opened from, to go back to once done.
  parentActivityRefId?: string;
  children: (form: CreateInPlanForm) => ReactNode;
}

export function CreateInPlanPanel<Result extends CreatedInTimePlan>(
  props: CreateInPlanPanelProps<Result>,
) {
  const { id } = useParams();
  const [query] = useSearchParams();
  const navigation = useNavigation();
  const topLevelInfo = useContext(TopLevelInfoContext);

  const { intentHandlers, inFlight, error, formKey } = useTimePlanCreateIntents(
    props.mutation,
    {
      timePlanRefId: id as string,
      timePlanView: query,
      extraFields: props.extraFields,
      activityRefIdAfterCreate: props.parentActivityRefId,
    },
  );

  const inputsEnabled = navigation.state === "idle" && !inFlight;

  return (
    <EntityPanel
      kind="leaf"
      fakeKey={`time-plan-${id}/${props.page}`}
      returnLocation={withTimePlanView(
        props.parentActivityRefId === undefined
          ? `/app/workspace/apps/time-plans/${id}`
          : `/app/workspace/apps/time-plans/${id}/${props.parentActivityRefId}`,
        query,
      )}
      inputsEnabled={inputsEnabled}
      intentHandlers={intentHandlers}
      freshFormKey={formKey}
    >
      <Fragment key={formKey}>
        {props.children({
          topLevelInfo,
          inputsEnabled,
          actionResult: error ?? undefined,
        })}
      </Fragment>
    </EntityPanel>
  );
}
