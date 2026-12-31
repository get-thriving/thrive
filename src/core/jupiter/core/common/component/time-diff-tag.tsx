import type { ADate, Timestamp } from "@jupiter/webapi-client";
import { DateTime } from "luxon";

import { FatChip } from "#/core/infra/component/chips";
import { aDateToDate } from "#/core/common/adate";
import { timestampToDate } from "#/core/common/timestamp";
import { ClientOnly } from "#/core/infra/component/client-only";

interface TimeDiffTagProps {
  today: ADate;
  labelPrefix: string;
  collectionTime: ADate | Timestamp;
  /** Largest unit only (`10m ago`, `5d ago`, …), rather than all of them (`1y 10m 5d ago`). */
  compact?: boolean;
}

/** A shorter label prefix, e.g. "Last modified" → "Modified". */
function abbreviatedTimeDiffLabelPrefix(labelPrefix: string): string {
  const match = /^Last\s+(.+)$/i.exec(labelPrefix.trim());
  if (match) {
    const rest = match[1];
    return rest.charAt(0).toUpperCase() + rest.slice(1);
  }
  return labelPrefix;
}

/** Compact text like `10y ago`, `10m ago` (months), `10d ago`, `5h ago`, `15min ago`. Uses full timestamp when present. */
function compactRelativeDiffAgo(collectionIso: string): string {
  const then = DateTime.fromISO(collectionIso);
  if (!then.isValid) {
    return "today";
  }
  const now = DateTime.now();
  if (then > now) {
    return "today";
  }
  const duration = now.diff(then, [
    "years",
    "months",
    "days",
    "hours",
    "minutes",
  ]);
  const o = duration.toObject();
  const y = Math.floor(o.years ?? 0);
  const mo = Math.floor(o.months ?? 0);
  const d = Math.floor(o.days ?? 0);
  const h = Math.floor(o.hours ?? 0);
  const mi = Math.floor(o.minutes ?? 0);

  if (y > 0) {
    return `${y}y ago`;
  }
  if (mo > 0) {
    return `${mo}m ago`;
  }
  if (d > 0) {
    return `${d}d ago`;
  }
  if (h > 0) {
    return `${h}h ago`;
  }
  if (mi > 0) {
    return `${mi}min ago`;
  }
  return "today";
}

export function TimeDiffTag(props: TimeDiffTagProps) {
  let diffStr = "";
  if (props.compact) {
    diffStr = compactRelativeDiffAgo(String(props.collectionTime));
  } else {
    const today = aDateToDate(props.today);
    const collectionTime = timestampToDate(props.collectionTime);
    const diff = today.diff(collectionTime, ["years", "months", "days"]);

    const parts = [
      { value: Math.ceil(diff.years), unit: "y" },
      { value: Math.ceil(diff.months), unit: "m" },
      { value: Math.ceil(diff.days), unit: "d" },
    ]
      .filter((part) => part.value > 0)
      .map((part) => `${part.value}${part.unit}`);

    diffStr = parts.length === 0 ? "today" : `${parts.join(" ")} ago`;
  }

  const labelPrefix = abbreviatedTimeDiffLabelPrefix(props.labelPrefix);

  return (
    <ClientOnly fallback={<></>}>
      {() => <FatChip label={`${labelPrefix} ${diffStr}`} color="info" />}
    </ClientOnly>
  );
}
