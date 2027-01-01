import type {
  ADate,
  Initiative,
  InitiativeMeasureEntry,
} from "@jupiter/webapi-client";
import { Alert, Button, Stack } from "@mui/material";

import { InitiativeStatusSelect } from "#/core/apps/initiatives/component/status-select";
import { InitiativeSummaryBar } from "#/core/apps/initiatives/component/summary";
import {
  initiativeRowFields,
  initiativeRowValues,
} from "#/core/apps/initiatives/inline-rows";
import { initiativeStatusOffer } from "#/core/apps/initiatives/status";
import { InlineRowField } from "#/core/infra/component/inline-row";
import { StrataSection } from "#/core/infra/component/strata-section";
import { useInlineRow } from "#/core/infra/component/use-inline-row";

interface InitiativeStandingSectionProps {
  /** The initiative's own page, whose action takes the status. */
  action: string;
  initiative: Initiative;
  measures: InitiativeMeasureEntry[];
  today: ADate;
  inputsEnabled: boolean;
}

/**
 * Where an initiative stands: its status, edited in place (ADR 0029), and its time.
 * Nothing but the user changes the status, so when the dates say that it should be
 * another, it is only offered.
 */
export function InitiativeStandingSection(
  props: InitiativeStandingSectionProps,
) {
  const status = useInlineRow({
    action: props.action,
    row: "status",
    saved: initiativeRowValues(props.initiative).status,
    toFields: initiativeRowFields.status,
  });
  const offer = props.inputsEnabled
    ? initiativeStatusOffer(props.initiative, status.value, props.today)
    : null;
  return (
    <StrataSection id="initiative-standing" fixed title="Standing">
      <Stack spacing={1.5} useFlexGap>
        <InlineRowField id="status" label="Status" row={status}>
          <InitiativeStatusSelect
            value={status.value}
            inputsEnabled={props.inputsEnabled}
            onChange={(value) => status.commit(value)}
          />
        </InlineRowField>
        {offer !== null && (
          <Alert
            severity="info"
            action={
              <Button
                size="small"
                color="inherit"
                onClick={() => status.commit(offer.to)}
              >
                {offer.text}
              </Button>
            }
          >
            {offer.why}
          </Alert>
        )}
        <InitiativeSummaryBar
          initiative={props.initiative}
          measures={props.measures}
          today={props.today}
        />
      </Stack>
    </StrataSection>
  );
}
