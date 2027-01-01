import type {
  InitiativeMeasure,
  InitiativeMeasureRole,
} from "@jupiter/webapi-client";
import { Add } from "@mui/icons-material";
import {
  Button,
  List,
  ListItem,
  ListItemButton,
  ListItemIcon,
  ListItemText,
  OutlinedInput,
  Stack,
  ToggleButton,
  ToggleButtonGroup,
  Typography,
} from "@mui/material";
import { useEffect, useRef, useState } from "react";
import { Link } from "react-router";

import { InitiativeSubjectIcon } from "#/core/apps/initiatives/sub/measure/component/subject-icon";
import {
  newMeasureLocation,
  newSubjectLocation,
} from "#/core/apps/initiatives/sub/measure/for-initiative";
import { initiativeMeasureRoleName } from "#/core/apps/initiatives/sub/measure/role";
import type { InitiativeSubjectTag } from "#/core/apps/initiatives/sub/measure/subject";
import { initiativeSubjectKind } from "#/core/apps/initiatives/sub/measure/subject";
import { entityLinkStd } from "#/core/common/entity-link";

/** Something that could be an outcome or an effort. */
export interface SubjectToPick {
  tag: InitiativeSubjectTag;
  refId: string;
  name: string;
  /** More about it than its kind, such as how often it comes up. */
  detail?: string;
}

interface InitiativeSubjectPickerProps {
  initiativeRefId: string;
  role: InitiativeMeasureRole | null;
  /** The kinds the workspace has the apps for. */
  tags: InitiativeSubjectTag[];
  subjects: SubjectToPick[];
  /** What the initiative has already, which cannot be added again. */
  measures: InitiativeMeasure[];
}

const MAX_SHOWN = 50;

/** Finds something by its name to add to an initiative, or goes to make a new one. */
export function InitiativeSubjectPicker(props: InitiativeSubjectPickerProps) {
  const textRef = useRef<HTMLInputElement>(null);
  useEffect(() => {
    textRef.current?.focus({ preventScroll: true });
  }, []);
  const [text, setText] = useState("");
  const [tag, setTag] = useState<InitiativeSubjectTag | null>(null);
  const wanted = text.trim().toLowerCase();
  const found = props.subjects.filter(
    (subject) =>
      (tag === null || subject.tag === tag) &&
      subject.name.toLowerCase().includes(wanted),
  );
  const roles = new Map(
    props.measures.map((measure) => [measure.subject as string, measure.role]),
  );

  return (
    <Stack spacing={1.5} useFlexGap>
      <OutlinedInput
        inputRef={textRef}
        placeholder="Type a name"
        inputProps={{ "aria-label": "Find by name" }}
        value={text}
        onChange={(event) => setText(event.target.value)}
      />
      <ToggleButtonGroup
        exclusive
        size="small"
        aria-label="Kind"
        value={tag}
        onChange={(_, value: InitiativeSubjectTag | null) => setTag(value)}
        sx={{ flexWrap: "wrap" }}
      >
        {props.tags.map((it) => (
          <ToggleButton key={it} value={it}>
            {initiativeSubjectKind(it).name}s
          </ToggleButton>
        ))}
      </ToggleButtonGroup>

      <List dense disablePadding aria-label="Found">
        {found.slice(0, MAX_SHOWN).map((subject) => {
          const role = roles.get(entityLinkStd(subject.tag, subject.refId));
          const kind = initiativeSubjectKind(subject.tag).name;
          return (
            <ListItem key={`${subject.tag}-${subject.refId}`} disablePadding>
              <ListItemButton
                component={Link}
                disabled={role !== undefined}
                to={newMeasureLocation(
                  props.initiativeRefId,
                  props.role,
                  subject,
                )}
              >
                <ListItemIcon sx={{ minWidth: "2rem" }}>
                  <InitiativeSubjectIcon tag={subject.tag} />
                </ListItemIcon>
                <ListItemText
                  primary={subject.name}
                  secondary={
                    role !== undefined
                      ? `Already an ${initiativeMeasureRoleName(role).toLowerCase()} here`
                      : subject.detail
                        ? `${kind}, ${subject.detail}`
                        : kind
                  }
                />
              </ListItemButton>
            </ListItem>
          );
        })}
      </List>
      {found.length === 0 && (
        <Typography color="text.secondary">Nothing by that name.</Typography>
      )}
      {found.length > MAX_SHOWN && (
        <Typography color="text.secondary">
          And {found.length - MAX_SHOWN} more. Type a name to find them.
        </Typography>
      )}

      <Stack
        direction="row"
        spacing={1}
        useFlexGap
        role="group"
        aria-label="Make a new one"
        sx={{ flexWrap: "wrap" }}
      >
        {(tag === null ? props.tags : [tag]).map((it) => (
          <Button
            key={it}
            size="small"
            variant="outlined"
            startIcon={<Add />}
            component={Link}
            to={newSubjectLocation(it, props.initiativeRefId, props.role)}
          >
            New {initiativeSubjectKind(it).name.toLowerCase()}
          </Button>
        ))}
      </Stack>
    </Stack>
  );
}
