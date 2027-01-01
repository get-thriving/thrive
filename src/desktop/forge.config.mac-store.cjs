const {
  outDir,
  packagerConfig,
  hooks,
  rebuildConfig,
  plugins,
} = require("./forge.config.common.cjs");
const {
  STORE_PROFILE_PATH,
  storeAppIdentity,
  storeInstallerIdentity,
} = require("./forge/signing.js");

module.exports = {
  outDir: outDir,
  packagerConfig: {
    ...packagerConfig,
    osxSign: process.env.QUICK
      ? undefined
      : {
          provisioningProfile: STORE_PROFILE_PATH,
          identity: storeAppIdentity(process.env.BUNDLE_ID),
          type: "distribution",
          verbose: true,
          hardenedRuntime: false,
          continueOnError: false,
        },
  },
  hooks: hooks,
  rebuildConfig: rebuildConfig,
  makers: [
    {
      name: "@electron-forge/maker-pkg",
      config: process.env.QUICK ? {} : { identity: storeInstallerIdentity() },
    },
  ],
  plugins: plugins,
};
