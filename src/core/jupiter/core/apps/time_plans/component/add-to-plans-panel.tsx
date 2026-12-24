// The page that adds something to time plans: the kind and feasability of the
// activities, and the plans to add them to, active ones first. A plan it is
// in already shows as picked, and cannot be unpicked.
import type { TimePlan } from "@jupiter/webapi-client";
import {
  TimePlanActivityFeasability,
  TimePlanActivityKind,
} from "@jupiter/webapi-client";
import { FormControl, FormLabel, Stack } from "@mui/material";
import { useContext, useState } from "react";

import {
  findTimePlansThatAreActive,
  sortTimePlansNaturally,
} from "#/core/apps/time_plans/root";
import { TimePlanStack } from "#/core/apps/time_plans/component/stack";
import { TimePlanActivityFeasabilitySelect } from "#/core/apps/time_plans/sub/activity/component/feasability-select";
import { TimePlanActivitKindSelect } from "#/core/apps/time_plans/sub/activity/component/kind-select";
import { FieldError, GlobalError } from "#/core/infra/component/errors";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import {
  ActionSingle,
  SectionActions,
} from "#/core/infra/component/section-actions";
import { SectionCard } from "#/core/infra/component/section-card";
import { useBigScreen } from "#/core/infra/component/use-big-screen";
import type { ActionResult } from "#/core/infra/action-result";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";

interface AddToPlansPanelProps {
  /** The page's id, such as `add-chore-to-plans`. */
  id: string;
  /** What it adds, for telling one from another as the panel animates. */
  targetRefId: string | null;
  /** The page of what it adds, which it goes back to. */
  returnLocation: string;
  inputsEnabled: boolean;
  actionData: ActionResult<unknown> | undefined;
  timePlans: Array<{ time_plan: TimePlan }>;
  /** The activities for what it adds there are already. */
  timePlanActivities: Array<{ time_plan: TimePlan }>;
}

export function AddToPlansPanel(props: AddToPlansPanelProps) {
  const topLevelInfo = useContext(TopLevelInfoContext);
  const isBigScreen = useBigScreen();

  const alreadyIncludedTimePlanRefIds = new Set(
    props.timePlanActivities.map((tpa) => tpa.time_plan.ref_id),
  );

  const [targetTimePlanRefIds, setTargetTimePlanRefIds] = useState(
    new Set<string>(),
  );

  const activeTimePlans = sortTimePlansNaturally(
    findTimePlansThatAreActive(
      props.timePlans.map((t) => t.time_plan),
      topLevelInfo.today,
    ),
  );
  const allTimePlans = sortTimePlansNaturally(
    props.timePlans.map((t) => t.time_plan),
  );

  const isPicked = (timePlan: TimePlan) =>
    targetTimePlanRefIds.has(timePlan.ref_id) ||
    alreadyIncludedTimePlanRefIds.has(timePlan.ref_id);
  const toggle = (timePlan: TimePlan) => {
    if (alreadyIncludedTimePlanRefIds.has(timePlan.ref_id)) {
      return;
    }
    setTargetTimePlanRefIds((refIds) => toggled(refIds, timePlan.ref_id));
  };

  return (
    <EntityPanel
      kind="leaf"
      key={props.id}
      fakeKey={`${props.id}/${props.targetRefId}`}
      returnLocation={props.returnLocation}
      inputsEnabled={props.inputsEnabled}
    >
      <GlobalError actionResult={props.actionData} />

      <SectionCard
        id={props.id}
        title="Add to Time Plans"
        actions={
          <SectionActions
            id={props.id}
            topLevelInfo={topLevelInfo}
            inputsEnabled={props.inputsEnabled}
            actions={[
              ActionSingle({
                text: "Add",
                value: "add",
                highlight: true,
              }),
            ]}
          />
        }
      >
        <Stack
          spacing={1.25}
          useFlexGap
          direction={isBigScreen ? "row" : "column"}
        >
          <FormControl fullWidth>
            <FormLabel id="kind">Kind</FormLabel>
            <TimePlanActivitKindSelect
              name="kind"
              defaultValue={TimePlanActivityKind.FINISH}
              inputsEnabled={props.inputsEnabled}
            />
            <FieldError actionResult={props.actionData} fieldName="/kind" />
          </FormControl>

          <FormControl fullWidth>
            <FormLabel id="feasability">Feasability</FormLabel>
            <TimePlanActivityFeasabilitySelect
              name="feasability"
              defaultValue={TimePlanActivityFeasability.MUST_DO}
              inputsEnabled={props.inputsEnabled}
            />
            <FieldError
              actionResult={props.actionData}
              fieldName="/feasability"
            />
          </FormControl>
        </Stack>

        <TimePlanStack
          label="Active Time Plans"
          topLevelInfo={topLevelInfo}
          timePlans={activeTimePlans}
          allowSelect
          selectedPredicate={isPicked}
          onClick={toggle}
        />

        <TimePlanStack
          id="all-time-plans"
          label="All Time Plans"
          topLevelInfo={topLevelInfo}
          timePlans={allTimePlans}
          allowSelect
          selectedPredicate={isPicked}
          onClick={toggle}
        />

        <input
          name="targetTimePlanRefIds"
          type="hidden"
          value={Array.from(targetTimePlanRefIds).join(",")}
        />
      </SectionCard>
    </EntityPanel>
  );
}

function toggled(refIds: Set<string>, refId: string): Set<string> {
  const result = new Set(refIds);
  if (result.has(refId)) {
    result.delete(refId);
  } else {
    result.add(refId);
  }
  return result;
}
