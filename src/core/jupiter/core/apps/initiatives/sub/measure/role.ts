import { InitiativeMeasureRole } from "@jupiter/webapi-client";

export function initiativeMeasureRoleName(role: InitiativeMeasureRole): string {
  switch (role) {
    case InitiativeMeasureRole.OUTCOME:
      return "Outcome";
    case InitiativeMeasureRole.EFFORT:
      return "Effort";
  }
}
