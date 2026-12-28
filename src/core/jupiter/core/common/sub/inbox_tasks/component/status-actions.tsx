import { InboxTaskStatus } from "@jupiter/webapi-client";
import { Button, ButtonGroup, CardActions, Stack } from "@mui/material";

/** What an inbox task in each status can be moved to, the first leading. */
const MOVES_BY_STATUS: Record<
  InboxTaskStatus,
  ReadonlyArray<readonly [intent: string, text: string]>
> = {
  [InboxTaskStatus.NOT_STARTED]: [
    ["mark-done", "Mark Done"],
    ["mark-not-done", "Mark Not Done"],
    ["start", "Start"],
    ["block", "Block"],
  ],
  [InboxTaskStatus.IN_PROGRESS]: [
    ["mark-done", "Mark Done"],
    ["mark-not-done", "Mark Not Done"],
    ["block", "Block"],
    ["stop", "Stop"],
  ],
  [InboxTaskStatus.BLOCKED]: [
    ["mark-done", "Mark Done"],
    ["mark-not-done", "Mark Not Done"],
    ["restart", "Restart"],
    ["stop", "Stop"],
  ],
  [InboxTaskStatus.DONE]: [["reactivate", "Reactivate"]],
  [InboxTaskStatus.NOT_DONE]: [["reactivate", "Reactivate"]],
};

/** The status each move of an inbox task leads to. */
const STATUS_AFTER_MOVE: Record<string, InboxTaskStatus> = {
  "mark-done": InboxTaskStatus.DONE,
  "mark-not-done": InboxTaskStatus.NOT_DONE,
  start: InboxTaskStatus.IN_PROGRESS,
  restart: InboxTaskStatus.IN_PROGRESS,
  block: InboxTaskStatus.BLOCKED,
  stop: InboxTaskStatus.NOT_STARTED,
  reactivate: InboxTaskStatus.NOT_STARTED,
};

export interface InboxTaskStatusMove {
  intent: string;
  text: string;
  /** The status the task is in after it. */
  to: InboxTaskStatus;
}

/** What an inbox task in a status can be moved to, the leading one first. */
export function inboxTaskStatusMoves(
  status: InboxTaskStatus,
): InboxTaskStatusMove[] {
  return MOVES_BY_STATUS[status].map(([intent, text]) => ({
    intent,
    text,
    to: STATUS_AFTER_MOVE[intent],
  }));
}

const DELAYS = [
  ["delay-1-day", "Delay by 1 Day"],
  ["delay-1-week", "Delay by 1 Week"],
  ["delay-1-month", "Delay by 1 Month"],
] as const;

interface InboxTaskStatusActionsProps {
  status: InboxTaskStatus;
  inputsEnabled: boolean;
  /** Whether the task's dates may be pushed back. */
  canDelay: boolean;
  /** Put before each intent, for a form that holds more than the task. */
  intentPrefix?: string;
}

/** The buttons that move an inbox task on, and push back its dates. */
export function InboxTaskStatusActions(props: InboxTaskStatusActionsProps) {
  const intentOf = (intent: string) =>
    props.intentPrefix ? `${props.intentPrefix}-${intent}` : intent;
  const moves = MOVES_BY_STATUS[props.status];
  // Done or not, the one way on is back: it does not lead.
  const leads = moves.length > 1;

  return (
    <CardActions sx={{ paddingLeft: "0px", paddingRight: "0px" }}>
      <Stack direction="column" spacing={1} sx={{ width: "100%" }}>
        <ButtonGroup fullWidth>
          {moves.map(([intent, text], index) => (
            <Button
              key={intent}
              size="small"
              variant={leads && index === 0 ? "contained" : "outlined"}
              disabled={!props.inputsEnabled}
              type="submit"
              name="intent"
              value={intentOf(intent)}
            >
              {text}
            </Button>
          ))}
        </ButtonGroup>

        {props.canDelay && (
          <ButtonGroup fullWidth>
            {DELAYS.map(([intent, text]) => (
              <Button
                key={intent}
                size="small"
                variant="outlined"
                disabled={!props.inputsEnabled}
                type="submit"
                name="intent"
                value={intentOf(intent)}
              >
                {text}
              </Button>
            ))}
          </ButtonGroup>
        )}
      </Stack>
    </CardActions>
  );
}
