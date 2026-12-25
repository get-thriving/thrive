import type { Difficulty, SchedulingParams } from "@jupiter/webapi-client";
import { Schedulability, WorkspaceFeature } from "@jupiter/webapi-client";
import {
  FormControl,
  FormLabel,
  InputLabel,
  OutlinedInput,
  Stack,
  ToggleButton,
  ToggleButtonGroup,
} from "@mui/material";
import { useContext, useEffect, useState } from "react";

import {
  DEFAULT_SCHEDULING_EVENT_COUNT,
  defaultSchedulingEventDurationMins,
  MAX_SCHEDULING_EVENT_COUNT,
  MAX_SCHEDULING_EVENT_DURATION_MINS,
  MIN_SCHEDULING_EVENT_COUNT,
  MIN_SCHEDULING_EVENT_DURATION_MINS,
  schedulabilityName,
} from "#/core/common/scheduling-params";
import { DurationMinsSelect } from "#/core/common/component/duration-mins-select";
import { FieldError } from "#/core/infra/component/errors";
import type { ActionResult } from "#/core/infra/action-result";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
import { isWorkspaceFeatureAvailable } from "#/core/workspaces/root";

interface SchedulingParamsBlockProps {
  inputsEnabled: boolean;
  // Set when the block sits next to another one posting the same field names.
  namePrefix?: string;
  fieldsPrefix?: string;
  schedulingParams?: SchedulingParams | null;
  // The difficulty of the work this entity generates, when the form tracks
  // one. It decides how long a block is until someone says otherwise.
  difficulty?: Difficulty | null;
  actionData?: ActionResult<unknown>;
  // Leaves out the block's own "Scheduling" label, for a row that names it.
  hideLabel?: boolean;
  // Told of every change a person makes, with the whole of what the block
  // shows: for an editor that saves as it goes.
  onChange?: (edit: SchedulingParamsBlockEdit) => void;
}

export interface SchedulingParamsBlockEdit {
  schedulability: Schedulability;
  eventDurationMins: number | null;
  eventCount: number | null;
}

/**
 * How the work an entity generates should be scheduled.
 *
 * Something like "no sweets today" is never placed in the calendar, and says
 * nothing more. Everything else takes up real time, so it always says how long
 * one block is and how many of them it needs.
 *
 * Scheduling only means something to a workspace with the calendar (the
 * Schedule feature). Without it the block shows nothing, but still posts what
 * is stored, so a form that saves every field it gets changes nothing here.
 */
export function SchedulingParamsBlock(props: SchedulingParamsBlockProps) {
  const initialSchedulability =
    props.schedulingParams?.schedulability ?? Schedulability.SCHEDULABLE;
  const [schedulability, setSchedulability] = useState(initialSchedulability);
  useEffect(() => {
    setSchedulability(initialSchedulability);
  }, [initialSchedulability]);

  // Until someone picks a duration it follows the difficulty, so changing the
  // difficulty on a create form carries it along. Once picked it stays put,
  // until the entity itself comes back with a different one.
  const difficultyDurationMins = defaultSchedulingEventDurationMins(
    props.difficulty,
  );
  const storedEventDurationMins =
    props.schedulingParams?.event_duration_mins ?? null;
  const [eventDurationMins, setEventDurationMins] = useState<number | null>(
    storedEventDurationMins ?? difficultyDurationMins,
  );
  const [eventDurationMinsPicked, setEventDurationMinsPicked] = useState(false);
  useEffect(() => {
    setEventDurationMinsPicked(false);
  }, [storedEventDurationMins]);
  useEffect(() => {
    if (eventDurationMinsPicked) {
      return;
    }
    setEventDurationMins(storedEventDurationMins ?? difficultyDurationMins);
  }, [
    storedEventDurationMins,
    difficultyDurationMins,
    eventDurationMinsPicked,
  ]);

  const initialEventCount =
    props.schedulingParams?.event_count ?? DEFAULT_SCHEDULING_EVENT_COUNT;
  const [eventCount, setEventCount] = useState<number | null>(
    initialEventCount,
  );
  useEffect(() => {
    setEventCount(initialEventCount);
  }, [initialEventCount]);

  const isSchedulable = schedulability === Schedulability.SCHEDULABLE;
  const topLevelInfo = useContext(TopLevelInfoContext);

  if (
    !isWorkspaceFeatureAvailable(
      topLevelInfo.workspace,
      WorkspaceFeature.SCHEDULE,
    )
  ) {
    return (
      <>
        <input
          type="hidden"
          name={constructFieldName(props.namePrefix, "schedulability")}
          value={schedulability}
        />
        {isSchedulable && (
          <>
            <input
              type="hidden"
              name={constructFieldName(
                props.namePrefix,
                "schedulingEventDurationMins",
              )}
              value={eventDurationMins ?? ""}
            />
            <input
              type="hidden"
              name={constructFieldName(
                props.namePrefix,
                "schedulingEventCount",
              )}
              value={eventCount ?? ""}
            />
          </>
        )}
      </>
    );
  }

  return (
    <Stack spacing={1.5} useFlexGap>
      <FormControl fullWidth>
        {!props.hideLabel && (
          <FormLabel id="schedulability">Scheduling</FormLabel>
        )}
        <ToggleButtonGroup
          value={schedulability}
          exclusive
          fullWidth
          size="small"
          aria-label="Scheduling"
          onChange={(_, newSchedulability) => {
            if (newSchedulability === null) {
              return;
            }
            setSchedulability(newSchedulability);
            props.onChange?.({
              schedulability: newSchedulability,
              eventDurationMins,
              eventCount,
            });
          }}
        >
          {Object.values(Schedulability).map((s) => (
            <ToggleButton key={s} value={s} disabled={!props.inputsEnabled}>
              {schedulabilityName(s)}
            </ToggleButton>
          ))}
        </ToggleButtonGroup>
        <input
          type="hidden"
          name={constructFieldName(props.namePrefix, "schedulability")}
          value={schedulability}
        />
        <FieldError
          actionResult={props.actionData}
          fieldName={constructFieldErrorName(
            props.fieldsPrefix,
            "schedulability",
          )}
        />
      </FormControl>

      {isSchedulable && (
        <Stack
          spacing={1}
          useFlexGap
          direction="row"
          sx={{ flexWrap: "wrap", alignItems: "flex-start" }}
        >
          <DurationMinsSelect
            name={constructFieldName(
              props.namePrefix,
              "schedulingEventDurationMins",
            )}
            label="Minutes"
            inputsEnabled={props.inputsEnabled}
            value={eventDurationMins}
            onChange={(newDurationMins) => {
              setEventDurationMinsPicked(true);
              setEventDurationMins(newDurationMins);
              props.onChange?.({
                schedulability,
                eventDurationMins: newDurationMins,
                eventCount,
              });
            }}
            minMins={MIN_SCHEDULING_EVENT_DURATION_MINS}
            maxMins={MAX_SCHEDULING_EVENT_DURATION_MINS}
            actionData={props.actionData}
            fieldName={constructFieldErrorName(
              props.fieldsPrefix,
              "scheduling_event_duration_mins",
            )}
          />

          <FormControl sx={{ width: "5rem" }}>
            <InputLabel
              htmlFor={`${constructFieldName(
                props.namePrefix,
                "schedulingEventCount",
              )}-input`}
              id="schedulingEventCount"
              shrink
              margin="dense"
            >
              Events
            </InputLabel>
            <OutlinedInput
              id={`${constructFieldName(
                props.namePrefix,
                "schedulingEventCount",
              )}-input`}
              label="Events"
              name={constructFieldName(
                props.namePrefix,
                "schedulingEventCount",
              )}
              type="number"
              inputProps={{
                min: MIN_SCHEDULING_EVENT_COUNT,
                max: MAX_SCHEDULING_EVENT_COUNT,
              }}
              readOnly={!props.inputsEnabled}
              disabled={!props.inputsEnabled}
              value={eventCount ?? ""}
              onChange={(e) => {
                const parsed = parseInt(e.target.value, 10);
                setEventCount(Number.isNaN(parsed) ? null : parsed);
              }}
              onBlur={() =>
                props.onChange?.({
                  schedulability,
                  eventDurationMins,
                  eventCount,
                })
              }
            />
            <FieldError
              actionResult={props.actionData}
              fieldName={constructFieldErrorName(
                props.fieldsPrefix,
                "scheduling_event_count",
              )}
            />
          </FormControl>
        </Stack>
      )}
    </Stack>
  );
}

function constructFieldName(
  namePrefix: string | undefined,
  fieldName: string,
): string {
  if (!namePrefix) {
    return fieldName;
  }
  return `${namePrefix}${
    fieldName.charAt(0).toUpperCase() + fieldName.slice(1)
  }`;
}

function constructFieldErrorName(
  fieldsPrefix: string | undefined,
  fieldName: string,
): string {
  if (!fieldsPrefix) {
    return `/${fieldName}`;
  }
  return `/${fieldsPrefix}_${fieldName}`;
}
