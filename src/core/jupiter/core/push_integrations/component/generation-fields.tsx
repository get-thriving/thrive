import type {
  PushGenerationExtraInfo,
  SchedulingParams,
} from "@jupiter/webapi-client";
import { InboxTaskStatus } from "@jupiter/webapi-client";
import {
  FormControl,
  FormLabel,
  InputLabel,
  MenuItem,
  OutlinedInput,
  Select,
} from "@mui/material";

import { DifficultySelect } from "#/core/common/component/difficulty-select";
import { EisenhowerSelect } from "#/core/common/component/eisenhower-select";
import { SchedulingParamsBlock } from "#/core/common/component/scheduling-params-block";
import { inboxTaskStatusName } from "#/core/common/sub/inbox_tasks/status";
import type { ActionResult } from "#/core/infra/action-result";
import { FieldError } from "#/core/infra/component/errors";

interface PushGenerationFieldsProps {
  extraInfo: PushGenerationExtraInfo;
  schedulingParams: SchedulingParams;
  inputsEnabled: boolean;
  actionData?: ActionResult<unknown>;
}

/**
 * What the task made from an email or a Slack message is to be like: its
 * name, status, importance, difficulty, dates and scheduling.
 */
export function PushGenerationFields(props: PushGenerationFieldsProps) {
  const { extraInfo, inputsEnabled, actionData } = props;

  return (
    <>
      <FormControl fullWidth>
        <InputLabel htmlFor="generationName-input" id="generationName">
          Generation Name
        </InputLabel>
        <OutlinedInput
          id="generationName-input"
          label="Generation Name"
          name="generationName"
          readOnly={!inputsEnabled}
          disabled={!inputsEnabled}
          defaultValue={extraInfo.name ?? undefined}
        />
        <FieldError actionResult={actionData} fieldName="/generation_name" />
      </FormControl>

      <FormControl fullWidth>
        <InputLabel id="generationStatus">Generation Status</InputLabel>
        <Select
          labelId="generationStatus"
          name="generationStatus"
          readOnly={!inputsEnabled}
          disabled={!inputsEnabled}
          defaultValue={extraInfo.status ?? InboxTaskStatus.NOT_STARTED}
          label="Generation Status"
        >
          {Object.values(InboxTaskStatus).map((s) => (
            <MenuItem key={s} value={s}>
              {inboxTaskStatusName(s)}
            </MenuItem>
          ))}
        </Select>
        <FieldError actionResult={actionData} fieldName="/generation_status" />
      </FormControl>

      <FormControl fullWidth>
        <FormLabel id="generationEisen">Generation Eisenhower</FormLabel>
        <EisenhowerSelect
          name="generationEisen"
          inputsEnabled={inputsEnabled}
          defaultValue={extraInfo.eisen}
        />
        <FieldError actionResult={actionData} fieldName="/generation_eisen" />
      </FormControl>

      <FormControl fullWidth>
        <FormLabel id="generationDifficulty">Generation Difficulty</FormLabel>
        <DifficultySelect
          name="generationDifficulty"
          inputsEnabled={inputsEnabled}
          defaultValue={extraInfo.difficulty}
        />
        <FieldError
          actionResult={actionData}
          fieldName="/generation_difficulty"
        />
      </FormControl>

      <FormControl fullWidth>
        <InputLabel
          htmlFor="generationActionableDate-input"
          id="generationActionableDate"
          shrink
        >
          Generation Actionable From
        </InputLabel>
        <OutlinedInput
          id="generationActionableDate-input"
          type="date"
          notched
          label="Generation Actionable From"
          readOnly={!inputsEnabled}
          disabled={!inputsEnabled}
          defaultValue={extraInfo.actionable_date ?? undefined}
          name="generationActionableDate"
        />
        <FieldError
          actionResult={actionData}
          fieldName="/generation_actionable_date"
        />
      </FormControl>

      <FormControl fullWidth>
        <InputLabel
          htmlFor="generationDueDate-input"
          id="generationDueDate"
          shrink
        >
          Generation Due At
        </InputLabel>
        <OutlinedInput
          id="generationDueDate-input"
          type="date"
          notched
          label="Generation Due At"
          readOnly={!inputsEnabled}
          disabled={!inputsEnabled}
          defaultValue={extraInfo.due_date ?? undefined}
          name="generationDueDate"
        />
        <FieldError
          actionResult={actionData}
          fieldName="/generation_due_date"
        />
      </FormControl>

      <SchedulingParamsBlock
        inputsEnabled={inputsEnabled}
        schedulingParams={props.schedulingParams}
        actionData={actionData}
      />
    </>
  );
}
