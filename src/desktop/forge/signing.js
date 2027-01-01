// What the Mac app is signed with, looked up on the machine that builds it.
//
// A certificate is found by its team, and not by the name of who holds it, so
// that one of a team the app has left is never picked. What is missing is said
// at once, before a build of several minutes fails on it.

import { execFileSync } from "node:child_process";
import { X509Certificate } from "node:crypto";
import fs from "node:fs";
import { parse } from "plist";

// The team that owns the app at Apple, as in the iOS project.
export const APPLE_TEAM_ID = "HT9F3N98GX";

export const STORE_PROFILE_PATH = "../../secrets/Thrive_MacOS.provisionprofile";

// Apple calls the certificates one thing where they are made, and another in the
// keychain.
const STORE_APP_NAMES = [
  "3rd Party Mac Developer Application: ",
  "Apple Distribution: ",
];
const STORE_INSTALLER_NAME = "3rd Party Mac Developer Installer: ";
const SITE_APP_NAME = "Developer ID Application: ";

/** The certificates of our team in the keychain that have their private key. */
function teamIdentities() {
  const listed = execFileSync("security", ["find-identity", "-v"], {
    encoding: "utf8",
  });
  return [...listed.matchAll(/^\s*\d+\) ([0-9A-F]{40}) "(.*)"$/gm)]
    .map(([, hash, name]) => ({ hash, name }))
    .filter(({ name }) => name.endsWith(`(${APPLE_TEAM_ID})`));
}

function readProfile() {
  return parse(
    execFileSync("security", ["cms", "-D", "-i", STORE_PROFILE_PATH], {
      encoding: "utf8",
    }),
  );
}

function findOne(identities, prefix, madeAs) {
  const found = identities.find(({ name }) => name.startsWith(prefix));
  if (found === undefined) {
    throw new Error(
      `The keychain has no "${madeAs}" certificate of the team ${APPLE_TEAM_ID}`,
    );
  }
  return found.hash;
}

/** The certificate that signs the app for the Mac App Store. */
export function storeAppIdentity(bundleId) {
  if (!fs.existsSync(STORE_PROFILE_PATH)) {
    throw new Error(
      "There is no secrets/Thrive_MacOS.provisionprofile, the Mac App Store profile of the app",
    );
  }
  const profile = readProfile();
  const appId = profile.Entitlements["com.apple.application-identifier"];
  if (appId !== `${APPLE_TEAM_ID}.${bundleId}`) {
    throw new Error(
      `The profile in secrets/Thrive_MacOS.provisionprofile is for ${appId}, and not ${APPLE_TEAM_ID}.${bundleId}`,
    );
  }
  if ("ProvisionedDevices" in profile || "ProvisionsAllDevices" in profile) {
    throw new Error(
      "The profile in secrets/Thrive_MacOS.provisionprofile is not one for the Mac App Store",
    );
  }
  if (new Date(profile.ExpirationDate) < new Date()) {
    throw new Error(
      "The profile in secrets/Thrive_MacOS.provisionprofile has expired",
    );
  }

  // The store only takes an app signed with a certificate its profile names.
  const allowed = new Set(
    profile.DeveloperCertificates.map((der) =>
      new X509Certificate(der).fingerprint.replaceAll(":", ""),
    ),
  );
  const found = teamIdentities().find(
    ({ hash, name }) =>
      allowed.has(hash) &&
      STORE_APP_NAMES.some((prefix) => name.startsWith(prefix)),
  );
  if (found === undefined) {
    throw new Error(
      `The keychain has no "Apple Distribution" or "Mac App Distribution" certificate of the team ${APPLE_TEAM_ID} that the profile in secrets/Thrive_MacOS.provisionprofile was made with`,
    );
  }
  return found.hash;
}

/** The certificate that signs the installer the Mac App Store takes. */
export function storeInstallerIdentity() {
  return findOne(
    teamIdentities(),
    STORE_INSTALLER_NAME,
    "Mac Installer Distribution",
  );
}

/** The certificate that signs the app people download from our site. */
export function siteAppIdentity() {
  return findOne(teamIdentities(), SITE_APP_NAME, "Developer ID Application");
}

/** What is still missing to sign and notarize both Mac apps. */
export function findSigningProblems(env) {
  const problems = [];
  for (const check of [
    () => storeAppIdentity(env.BUNDLE_ID),
    storeInstallerIdentity,
    siteAppIdentity,
  ]) {
    try {
      check();
    } catch (error) {
      problems.push(error.message);
    }
  }
  for (const name of ["APPLE_ID", "APPLE_NOTARIZATION_PASSWORD"]) {
    if (!env[name]) {
      problems.push(`secrets/Config.secrets has no ${name}`);
    }
  }
  return problems;
}
