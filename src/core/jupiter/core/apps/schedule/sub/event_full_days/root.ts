import type { ScheduleEventFullDays } from "@jupiter/webapi-client";
import { ScheduleStreamSource } from "@jupiter/webapi-client";

export function isCorePropertyEditable(event: ScheduleEventFullDays): boolean {
  return event.source === ScheduleStreamSource.USER;
}
