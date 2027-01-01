import { beforeEach, describe, expect, it, vi } from "vitest";

const mocks = vi.hoisted(() => ({
  execFileSync: vi.fn(),
  existsSync: vi.fn(),
}));

vi.mock("node:child_process", () => ({ execFileSync: mocks.execFileSync }));
vi.mock("node:fs", () => ({ default: { existsSync: mocks.existsSync } }));
// A certificate of the profile is here only its hash.
vi.mock("node:crypto", () => ({
  X509Certificate: class {
    constructor(der) {
      this.fingerprint = Buffer.from(der).toString().match(/../g).join(":");
    }
  },
}));

import {
  APPLE_TEAM_ID,
  findSigningProblems,
  siteAppIdentity,
  storeAppIdentity,
  storeInstallerIdentity,
} from "./signing.js";

const BUNDLE_ID = "org.example.app";
const OLD_TEAM = "OLDTEAM123";
const hash = (digit) => digit.repeat(40);

const OURS = [
  [
    hash("A"),
    `3rd Party Mac Developer Application: Someone (${APPLE_TEAM_ID})`,
  ],
  [hash("B"), `3rd Party Mac Developer Installer: Someone (${APPLE_TEAM_ID})`],
  [hash("C"), `Developer ID Application: Someone (${APPLE_TEAM_ID})`],
];
const OF_THE_OLD_TEAM = [
  [hash("D"), `3rd Party Mac Developer Application: Someone (${OLD_TEAM})`],
  [hash("E"), `3rd Party Mac Developer Installer: Someone (${OLD_TEAM})`],
  [hash("F"), `Developer ID Application: Someone (${OLD_TEAM})`],
];

function profile({
  appId = `${APPLE_TEAM_ID}.${BUNDLE_ID}`,
  expires = "2999-01-01T00:00:00Z",
  certificates = [hash("A")],
  extra = "",
} = {}) {
  const data = certificates
    .map((it) => `<data>${Buffer.from(it).toString("base64")}</data>`)
    .join("");
  return `<?xml version="1.0" encoding="UTF-8"?>
<plist version="1.0"><dict>
<key>Entitlements</key><dict><key>com.apple.application-identifier</key><string>${appId}</string></dict>
<key>ExpirationDate</key><date>${expires}</date>
<key>DeveloperCertificates</key><array>${data}</array>${extra}
</dict></plist>`;
}

describe("what the Mac app is signed with", () => {
  let identities;
  let profileText;

  beforeEach(() => {
    identities = [...OF_THE_OLD_TEAM, ...OURS];
    profileText = profile();
    mocks.existsSync.mockReturnValue(true);
    mocks.execFileSync.mockImplementation((command, [action]) =>
      action === "cms"
        ? profileText
        : identities
            .map(([id, name], index) => `  ${index + 1}) ${id} "${name}"\n`)
            .join("") + `     ${identities.length} valid identities found\n`,
    );
  });

  it("is the certificates of our team, and not of one it has left", () => {
    expect(storeAppIdentity(BUNDLE_ID)).toBe(hash("A"));
    expect(storeInstallerIdentity()).toBe(hash("B"));
    expect(siteAppIdentity()).toBe(hash("C"));
  });

  it("is the one the store's profile was made with, when there are several", () => {
    identities.push([
      hash("9"),
      `Apple Distribution: Someone (${APPLE_TEAM_ID})`,
    ]);
    profileText = profile({ certificates: [hash("8"), hash("9")] });

    expect(storeAppIdentity(BUNDLE_ID)).toBe(hash("9"));
  });

  it.each([
    [
      "was made with a certificate that isn't here",
      { certificates: [] },
      /made with/,
    ],
    [
      "names one that does not sign apps",
      { certificates: [hash("B")] },
      /made with/,
    ],
    [
      "is of the old team",
      { appId: `${OLD_TEAM}.${BUNDLE_ID}` },
      /is for OLDTEAM123/,
    ],
    ["has expired", { expires: "2020-01-01T00:00:00Z" }, /has expired/],
    [
      "is for development",
      { extra: "<key>ProvisionedDevices</key><array/>" },
      /not one for the Mac App Store/,
    ],
    [
      "is for outside the store",
      { extra: "<key>ProvisionsAllDevices</key><true/>" },
      /not one for the Mac App Store/,
    ],
  ])("stops at a profile that %s", (_, options, message) => {
    profileText = profile(options);

    expect(() => storeAppIdentity(BUNDLE_ID)).toThrow(message);
  });

  it("finds no problem when all is there", () => {
    expect(
      findSigningProblems({
        BUNDLE_ID,
        APPLE_ID: "someone",
        APPLE_NOTARIZATION_PASSWORD: "secret",
      }),
    ).toEqual([]);
  });

  it("says all that is missing at once", () => {
    identities = OF_THE_OLD_TEAM;
    mocks.existsSync.mockReturnValue(false);

    expect(findSigningProblems({ BUNDLE_ID })).toEqual([
      "There is no secrets/Thrive_MacOS.provisionprofile, the Mac App Store profile of the app",
      `The keychain has no "Mac Installer Distribution" certificate of the team ${APPLE_TEAM_ID}`,
      `The keychain has no "Developer ID Application" certificate of the team ${APPLE_TEAM_ID}`,
      "secrets/Config.secrets has no APPLE_ID",
      "secrets/Config.secrets has no APPLE_NOTARIZATION_PASSWORD",
    ]);
  });
});
