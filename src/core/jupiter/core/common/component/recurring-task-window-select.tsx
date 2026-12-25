import type {
  RecurringTaskDueAtDay,
  RecurringTaskDueAtMonth,
} from "@jupiter/webapi-client";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";
import {
  FormControl,
  InputLabel,
  MenuItem,
  Select,
  Stack,
} from "@mui/material";

import { useBigScreen } from "#/core/infra/component/use-big-screen";

/** When in its period a recurring task is actionable from and due at. */
export interface RecurringTaskWindow {
  actionableFromDay: RecurringTaskDueAtDay | null;
  actionableFromMonth: RecurringTaskDueAtMonth | null;
  dueAtDay: RecurringTaskDueAtDay | null;
  dueAtMonth: RecurringTaskDueAtMonth | null;
}

interface RecurringTaskWindowSelectProps {
  id: string;
  period: RecurringTaskPeriod;
  value: RecurringTaskWindow;
  inputsEnabled: boolean;
  onChange: (value: RecurringTaskWindow) => void;
}

interface Choice {
  value: number;
  text: string;
}

const MONTHS = [
  "Jan",
  "Feb",
  "Mar",
  "Apr",
  "May",
  "Jun",
  "Jul",
  "Aug",
  "Sep",
  "Oct",
  "Nov",
  "Dec",
];

/** The days of a period a task can be actionable from or due at. */
export function windowDayChoices(period: RecurringTaskPeriod): Choice[] {
  const count = period === RecurringTaskPeriod.WEEKLY ? 7 : 31;
  return Array.from({ length: count }, (_, i) => ({
    value: i + 1,
    text: String(i + 1),
  }));
}

/** The months of a period: of its quarter, or of its year. None otherwise. */
export function windowMonthChoices(period: RecurringTaskPeriod): Choice[] {
  switch (period) {
    case RecurringTaskPeriod.QUARTERLY:
      return [1, 2, 3].map((month) => ({
        value: month,
        text: [0, 3, 6, 9].map((first) => MONTHS[first + month - 1]).join("/"),
      }));
    case RecurringTaskPeriod.YEARLY:
      return MONTHS.map((text, i) => ({ value: i + 1, text }));
    default:
      return [];
  }
}

/**
 * Picks when in its period a task is actionable from and due at, as one
 * value: a daily task has no window, a weekly or monthly one has days, a
 * quarterly or yearly one days and months.
 */
export function RecurringTaskWindowSelect(
  props: RecurringTaskWindowSelectProps,
) {
  const isBigScreen = useBigScreen();
  const days = windowDayChoices(props.period);
  const months = windowMonthChoices(props.period);

  const select = (
    field: keyof RecurringTaskWindow,
    label: string,
    choices: Choice[],
  ) => (
    <FormControl fullWidth size="small">
      <InputLabel id={`${props.id}-${field}-label`}>{label}</InputLabel>
      <Select
        labelId={`${props.id}-${field}-label`}
        id={`${props.id}-${field}`}
        label={label}
        disabled={!props.inputsEnabled}
        value={props.value[field] ?? ""}
        onChange={(event) => {
          const raw = event.target.value as number | "";
          props.onChange({
            ...props.value,
            [field]: raw === "" ? null : Number(raw),
          });
        }}
      >
        <MenuItem value="">Any</MenuItem>
        {choices.map((choice) => (
          <MenuItem key={choice.value} value={choice.value}>
            {choice.text}
          </MenuItem>
        ))}
      </Select>
    </FormControl>
  );

  return (
    <Stack spacing={1} useFlexGap>
      <Stack direction={isBigScreen ? "row" : "column"} spacing={1} useFlexGap>
        {months.length > 0 &&
          select("actionableFromMonth", "Actionable from month", months)}
        {select("actionableFromDay", "Actionable from day", days)}
      </Stack>
      <Stack direction={isBigScreen ? "row" : "column"} spacing={1} useFlexGap>
        {months.length > 0 && select("dueAtMonth", "Due at month", months)}
        {select("dueAtDay", "Due at day", days)}
      </Stack>
    </Stack>
  );
}
