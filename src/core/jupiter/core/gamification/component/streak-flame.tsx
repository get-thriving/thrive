import type { StreakLayerState } from "#/core/gamification/streaks";
import { strataColors } from "#/core/infra/component/strata-tokens";

// The two shapes of the "LocalFireDepartment" icon of MUI, apart.
const OUTER =
  "m16 6-.44.55C14.38 8.02 12 7.19 12 5.3V2S4 6 4 13c0 2.92 1.56 5.47 3.89 6.86-.56-.79-.89-1.76-.89-2.8 0-1.32.52-2.56 1.47-3.5L12 10.1l3.53 3.47c.95.93 1.47 2.17 1.47 3.5 0 1.02-.31 1.96-.85 2.75 1.89-1.15 3.29-3.06 3.71-5.3.66-3.55-1.07-6.9-3.86-8.52z";
const CORE =
  "m12 12.9-2.13 2.09c-.56.56-.87 1.29-.87 2.07C9 18.68 10.35 20 12 20s3-1.32 3-2.94c0-.78-.31-1.52-.87-2.07z";

interface StreakFlameProps {
  size: number;
  /** The outer flame: any task. */
  task: StreakLayerState;
  /** The inner flame: any habit. */
  habit: StreakLayerState;
}

/** The flame of the streaks, with a layer for each. What it says is next to it. */
export function StreakFlame(props: StreakFlameProps) {
  return (
    <svg
      aria-hidden="true"
      width={props.size}
      height={props.size}
      viewBox="3 1 18 20"
      style={{ display: "block", flex: "none" }}
    >
      <Layer path={OUTER} state={props.task} />
      <Layer path={CORE} state={props.habit} />
    </svg>
  );
}

function Layer(props: { path: string; state: StreakLayerState }) {
  if (props.state === "lit") {
    return (
      <path d={props.path} fill={strataColors.teal} data-state={props.state} />
    );
  }
  return (
    <path
      d={props.path}
      fill="none"
      stroke={
        props.state === "open" ? strataColors.amber : strataColors.lineStrong
      }
      strokeWidth="1.2"
      strokeLinejoin="round"
      data-state={props.state}
    />
  );
}
