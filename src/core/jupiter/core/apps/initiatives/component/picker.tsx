import type {
  InitiativeFindResultEntry,
  InitiativeMeasure,
} from "@jupiter/webapi-client";
import { InitiativeStatus } from "@jupiter/webapi-client";
import { Add } from "@mui/icons-material";
import {
  Button,
  List,
  ListItem,
  ListItemButton,
  ListItemText,
  Stack,
  Typography,
} from "@mui/material";
import { Link } from "react-router";

import { initiativeDatesName } from "#/core/apps/initiatives/initiative-date";
import { newInitiativeForLocation } from "#/core/apps/initiatives/new-initiative";
import { sortInitiativesNaturally } from "#/core/apps/initiatives/root";
import { initiativeStatusName } from "#/core/apps/initiatives/status";
import { newMeasureLocation } from "#/core/apps/initiatives/sub/measure/for-initiative";
import { initiativeMeasureRoleName } from "#/core/apps/initiatives/sub/measure/role";
import type { InitiativeSubjectLink } from "#/core/apps/initiatives/sub/measure/subject";
import { initiativeSubjectKind } from "#/core/apps/initiatives/sub/measure/subject";

interface InitiativePickerProps {
  subject: InitiativeSubjectLink;
  entries: InitiativeFindResultEntry[];
  /** What the subject is in already, where it cannot be added again. */
  measures: InitiativeMeasure[];
}

/**
 * Finds the initiative to add something to, or goes to make a new one. Those that are
 * finished are not offered.
 */
export function InitiativePicker(props: InitiativePickerProps) {
  const entries = sortInitiativesNaturally(props.entries).filter(
    ({ initiative }) => initiative.status !== InitiativeStatus.FINISHED,
  );
  const roles = new Map(
    props.measures.map((it) => [it.initiative_ref_id, it.role]),
  );
  return (
    <Stack spacing={1.5} useFlexGap sx={{ alignItems: "flex-start" }}>
      <List
        dense
        disablePadding
        aria-label="Initiatives"
        sx={{ width: "100%" }}
      >
        {entries.map(({ initiative }) => {
          const role = roles.get(initiative.ref_id);
          const dates = initiativeDatesName(
            initiative.start_date,
            initiative.end_date,
          );
          return (
            <ListItem key={initiative.ref_id} disablePadding>
              <ListItemButton
                component={Link}
                disabled={role !== undefined}
                to={newMeasureLocation(initiative.ref_id, null, props.subject)}
              >
                <ListItemText
                  primary={initiative.name}
                  secondary={
                    role !== undefined
                      ? `Already an ${initiativeMeasureRoleName(role).toLowerCase()} here`
                      : `${initiativeStatusName(initiative.status)}, ${dates}`
                  }
                />
              </ListItemButton>
            </ListItem>
          );
        })}
      </List>
      {entries.length === 0 && (
        <Typography color="text.secondary">
          There is no initiative under way to add this{" "}
          {initiativeSubjectKind(props.subject.tag).name.toLowerCase()} to.
        </Typography>
      )}
      <Button
        size="small"
        variant="outlined"
        startIcon={<Add />}
        component={Link}
        to={newInitiativeForLocation(props.subject)}
      >
        New initiative
      </Button>
    </Stack>
  );
}
