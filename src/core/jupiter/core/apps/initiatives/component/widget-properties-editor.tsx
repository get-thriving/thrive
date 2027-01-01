import type { EntityId, Initiative } from "@jupiter/webapi-client";
import { Alert, Autocomplete, Stack, TextField } from "@mui/material";
import { useState } from "react";

import { sortInitiativesNaturally } from "#/core/apps/initiatives/root";
import { initiativeStatusName } from "#/core/apps/initiatives/status";
import { autocompleteSingleLineSx } from "#/core/common/component/autocomplete";

interface InitiativeWidgetPropertiesEditorProps {
  /** The form field the ref id of the chosen initiative is submitted in. */
  name: string;
  allInitiatives: Initiative[];
  defaultValue: EntityId | null;
  inputsEnabled: boolean;
  /** Called with the one chosen, or none, each time it changes, to save it. */
  onChange?: (refId: EntityId | null) => void;
}

/** Picks the initiative that a widget shows. */
export function InitiativeWidgetPropertiesEditor(
  props: InitiativeWidgetPropertiesEditorProps,
) {
  const [refId, setRefId] = useState(props.defaultValue);
  const options = sortInitiativesNaturally(
    props.allInitiatives.map((initiative) => ({ initiative })),
  ).map(({ initiative }) => initiative);
  const chosen = options.find((it) => it.ref_id === refId) ?? null;
  return (
    <Stack spacing={2} useFlexGap>
      <Autocomplete
        autoHighlight
        id={props.name}
        options={options}
        disabled={!props.inputsEnabled}
        sx={autocompleteSingleLineSx}
        value={chosen}
        onChange={(_, initiative) => {
          const newRefId = initiative?.ref_id ?? null;
          setRefId(newRefId);
          props.onChange?.(newRefId);
        }}
        groupBy={(initiative) => initiativeStatusName(initiative.status)}
        getOptionKey={(initiative) => initiative.ref_id}
        getOptionLabel={(initiative) => initiative.name}
        isOptionEqualToValue={(option, value) => option.ref_id === value.ref_id}
        renderInput={(params) => (
          <TextField {...params} label="Initiative to show" />
        )}
      />
      <input type="hidden" name={props.name} value={chosen?.ref_id ?? ""} />
      {refId !== null && chosen === null && (
        <Alert severity="info">
          The initiative this widget showed is archived or no longer available
          to you. Pick another for it to show.
        </Alert>
      )}
    </Stack>
  );
}
