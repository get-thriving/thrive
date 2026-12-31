import { DateTime } from "luxon";
import { z } from "zod";

/** A date as a query or a form gives it: all of it a `YYYY-MM-DD`, of a day there is. */
export const ADATE_PATTERN = /^[0-9]{4}-[0-9]{2}-[0-9]{2}$/u;

export const aDateSchema = z
  .string()
  .regex(ADATE_PATTERN)
  .refine((value) => DateTime.fromISO(value).isValid, {
    message: "Not a day there is",
  });
