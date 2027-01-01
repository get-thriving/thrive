const {
  outDir,
  packagerConfig,
  hooks,
  rebuildConfig,
  plugins,
} = require("./forge.config.common.cjs");
const { APPLE_TEAM_ID, siteAppIdentity } = require("./forge/signing.js");

module.exports = {
  outDir: outDir,
  packagerConfig: {
    ...packagerConfig,
    osxSign: process.env.QUICK
      ? undefined
      : {
          // No provisioning profile: ours is for the Mac App Store. With one, the app
          // is signed as asking for what the profile grants, and macOS does not
          // open an app from outside the store that asks with a store's profile.
          identity: siteAppIdentity(),
          type: "distribution",
          verbose: true,
          hardenedRuntime: true,
          continueOnError: false,
        },
    osxNotarize: process.env.QUICK
      ? undefined
      : {
          appleId: process.env.APPLE_ID,
          teamId: APPLE_TEAM_ID,
          appleIdPassword: process.env.APPLE_NOTARIZATION_PASSWORD,
          verbose: true,
          wait: false,
          continueOnError: false,
        },
  },
  hooks: hooks,
  rebuildConfig: rebuildConfig,
  makers: [
    {
      name: "@electron-forge/maker-dmg",
      config: {
        icon: "assets/jupiter.icns",
      },
    },
  ],
  plugins: plugins,
};
