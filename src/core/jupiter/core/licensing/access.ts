import {
  type Access,
  AccessState,
  LicenseChannel,
  LicenseSource,
  LicenseStatus,
} from "@jupiter/webapi-client";
import type { DateTime } from "luxon";

import { timestampToDate } from "#/core/common/timestamp";

/**
 * Where a self-hosted instance's license is bought: the store of the hosted
 * Thrive, as the license is issued and signed there (ADR 0024).
 */
export const SELF_HOSTED_STORE_URL =
  "https://app.get-thriving.com/app/store/self-hosted";

export function accessStateName(state: AccessState): string {
  switch (state) {
    case AccessState.LICENSED:
      return "Licensed";
    case AccessState.GRACE:
      return "In grace";
    case AccessState.TRIAL:
      return "Trial";
    case AccessState.READ_ONLY:
      return "Read-only";
  }
}

export function licenseSourceName(source: LicenseSource): string {
  switch (source) {
    case LicenseSource.INITIAL:
      return "Trial";
    case LicenseSource.STRIPE:
      return "Subscription";
    case LicenseSource.MANUAL:
      return "Issued by hand";
    case LicenseSource.UPLOAD:
      return "Uploaded";
  }
}

export function licenseChannelName(channel: LicenseChannel): string {
  switch (channel) {
    case LicenseChannel.HOSTED:
      return "Hosted";
    case LicenseChannel.SELF_HOSTED:
      return "Self-hosted";
  }
}

export function licenseStatusName(status: LicenseStatus): string {
  switch (status) {
    case LicenseStatus.ACTIVE:
      return "Active";
    case LicenseStatus.SUPERSEDED:
      return "Replaced";
    case LicenseStatus.REVOKED:
      return "Revoked";
  }
}

/** From this many days left, a trial is something to act on. */
export const TRIAL_ENDING_SOON_DAYS = 7;

export const LICENSE_PAGE = "/app/workspace/admin/license";

export interface LicenseBannerAudience {
  /** On an instance a license is the instance's, and not the user's own. */
  onInstance: boolean;
  /** Admins of an instance can do something about it. */
  isAdmin: boolean;
}

export interface LicenseBannerContent {
  severity: "info" | "warning" | "error";
  text: string;
  /** Where an admin goes to do something about it. */
  manageLink?: string;
}

function daysLeftUntil(endsAt: string | null | undefined, now: DateTime) {
  if (endsAt === null || endsAt === undefined) {
    return null;
  }
  const days = timestampToDate(endsAt).diff(now, "days").days;
  return Math.max(0, Math.ceil(days));
}

function inDays(days: number): string {
  if (days === 0) {
    return "today";
  }
  return days === 1 ? "in 1 day" : `in ${days} days`;
}

/**
 * What to tell the user about their license, if anything: the trial running
 * down, the grace after a license, or no license at all. A licensed user is
 * told nothing.
 *
 * A read-only state says what that means: nothing can be added or changed, and
 * everything can still be looked at, archived and removed (ADR 0024).
 */
export function licenseBanner(
  access: Access | null | undefined,
  now: DateTime,
  audience: LicenseBannerAudience,
): LicenseBannerContent | null {
  if (access === null || access === undefined) {
    return null;
  }

  const subject = audience.onInstance ? "This instance's" : "Your";
  const daysLeft = daysLeftUntil(access.ends_at, now);
  let severity: LicenseBannerContent["severity"];
  let text: string;

  switch (access.state) {
    case AccessState.LICENSED:
      return null;
    case AccessState.TRIAL:
      severity =
        daysLeft !== null && daysLeft <= TRIAL_ENDING_SOON_DAYS
          ? "warning"
          : "info";
      text =
        daysLeft === null
          ? `${subject} trial is on.`
          : `${subject} trial ends ${inDays(daysLeft)}.`;
      break;
    case AccessState.GRACE:
      severity = "warning";
      text =
        daysLeft === null
          ? `${subject} license has run out.`
          : `${subject} license has run out. There are ${daysLeft} ${
              daysLeft === 1 ? "day" : "days"
            } of grace left.`;
      break;
    case AccessState.READ_ONLY:
      severity = "error";
      text = `${subject} license has run out, so nothing can be added or changed. You can still look at everything, archive and remove things.`;
      break;
  }

  if (!audience.onInstance) {
    return { severity, text };
  }
  if (audience.isAdmin) {
    return { severity, text, manageLink: LICENSE_PAGE };
  }
  return {
    severity,
    text: `${text} Ask an admin of this instance to renew it.`,
  };
}
