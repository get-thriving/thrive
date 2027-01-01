import type { InitiativeDate } from "@jupiter/webapi-client";
import { ChevronLeft, ChevronRight, ExpandMore } from "@mui/icons-material";
import {
  Box,
  Button,
  IconButton,
  Popover,
  Stack,
  Typography,
} from "@mui/material";
import { useState } from "react";

import {
  dayName,
  initiativeDateFirstDay,
  initiativeDateLastDay,
  initiativeDateName,
  initiativeDateYear,
  initiativeMonth,
  initiativeQuarter,
} from "#/core/apps/initiatives/initiative-date";

interface InitiativeDateInputProps {
  /** The form field the date goes in. */
  name: string;
  label: string;
  /** Which end of the initiative it is, which is the day it stands for. */
  edge: "start" | "end";
  value: InitiativeDate;
  inputsEnabled: boolean;
  onChange: (date: InitiativeDate) => void;
}

const QUARTERS = [1, 2, 3, 4];

/** Picks the month or the quarter an initiative starts or ends in. */
export function InitiativeDateInput(props: InitiativeDateInputProps) {
  const [anchor, setAnchor] = useState<HTMLElement | null>(null);
  const [year, setYear] = useState(initiativeDateYear(props.value));
  const option = (date: InitiativeDate) => (
    <Button
      key={date}
      size="small"
      variant={date === props.value ? "contained" : "outlined"}
      aria-pressed={date === props.value}
      aria-label={initiativeDateName(date)}
      onClick={() => {
        props.onChange(date);
        setAnchor(null);
      }}
    >
      {initiativeDateName(date).split(" ")[0]}
    </Button>
  );
  return (
    <Box sx={{ flexGrow: 1, minWidth: 0 }}>
      <input type="hidden" name={props.name} value={props.value} />
      <Button
        fullWidth
        variant="outlined"
        color="inherit"
        endIcon={<ExpandMore />}
        disabled={!props.inputsEnabled}
        aria-haspopup="dialog"
        aria-expanded={anchor !== null}
        aria-label={`${props.label}: ${initiativeDateName(props.value)}`}
        onClick={(event) => {
          setYear(initiativeDateYear(props.value));
          setAnchor(event.currentTarget);
        }}
        sx={{ justifyContent: "space-between" }}
      >
        <span>
          {props.label} {initiativeDateName(props.value)}
        </span>
      </Button>
      <Popover
        open={anchor !== null}
        anchorEl={anchor}
        onClose={() => setAnchor(null)}
        anchorOrigin={{ vertical: "bottom", horizontal: "left" }}
        slotProps={{
          paper: { role: "dialog", "aria-label": props.label },
        }}
      >
        <Stack spacing={1} sx={{ p: 1.5, width: "20rem", maxWidth: "90vw" }}>
          <Stack
            direction="row"
            sx={{ alignItems: "center", justifyContent: "space-between" }}
          >
            <IconButton
              size="small"
              aria-label="The year before"
              onClick={() => setYear(year - 1)}
            >
              <ChevronLeft />
            </IconButton>
            <Typography sx={{ fontWeight: 600 }}>{year}</Typography>
            <IconButton
              size="small"
              aria-label="The year after"
              onClick={() => setYear(year + 1)}
            >
              <ChevronRight />
            </IconButton>
          </Stack>
          <Box
            sx={{
              display: "grid",
              gridTemplateColumns: "repeat(4, 1fr)",
              gap: 0.75,
            }}
          >
            {QUARTERS.flatMap((quarter) => [
              option(initiativeQuarter(year, quarter)),
              ...[2, 1, 0].map((before) =>
                option(initiativeMonth(year, quarter * 3 - before)),
              ),
            ])}
          </Box>
          <Typography variant="caption" color="text.secondary">
            {props.edge === "start"
              ? `A whole quarter or a single month. It starts on the first day, now ${dayName(initiativeDateFirstDay(props.value))}.`
              : `A whole quarter or a single month. It ends on the last day, now ${dayName(initiativeDateLastDay(props.value))}.`}
          </Typography>
        </Stack>
      </Popover>
    </Box>
  );
}
