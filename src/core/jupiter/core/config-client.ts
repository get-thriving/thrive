import {
  Env,
  Hosting,
  Instance,
  JupiterAuthProvider,
  JupiterCommerceBackend,
  JupiterCrmBackend,
  JupiterLocationResolver,
  JupiterNotificationsBackend,
  JupiterTelemetry,
  Universe,
} from "@jupiter/webapi-client";
import { createContext } from "react";

import type { GlobalPropertiesServer } from "#/core/config-server";

export interface GlobalPropertiesClient {
  publicName: string;
  description: string;
  universe: Universe;
  hosting: Hosting;
  env: Env;
  instance: Instance;
  version: string;
  authProvider: JupiterAuthProvider;
  telemetry: JupiterTelemetry;
  crmBackend: JupiterCrmBackend;
  commerceBackend: JupiterCommerceBackend;
  notificationsBackend: JupiterNotificationsBackend;
  locationResolver: JupiterLocationResolver;
  hostedGlobalDomain: string;
  communityUrl: string;
  termsOfServiceUrl: string;
  privacyPolicyUrl: string;
}

export const GlobalPropertiesContext = createContext<GlobalPropertiesClient>({
  publicName: "FAKE-FAKE",
  description: "FAKE-FAKE",
  universe: "dev",
  hosting: Hosting.LOCAL,
  env: Env.LOCAL,
  instance: "Main",
  version: "FAKE-FAKE",
  authProvider: JupiterAuthProvider.LOCAL,
  telemetry: JupiterTelemetry.LOCAL,
  crmBackend: JupiterCrmBackend.NOOP,
  commerceBackend: JupiterCommerceBackend.NOOP,
  notificationsBackend: JupiterNotificationsBackend.NOOP,
  locationResolver: JupiterLocationResolver.NOOP,
  hostedGlobalDomain: "FAKE-FAKE",
  communityUrl: "FAKE-FAKE",
  termsOfServiceUrl: "FAKE-FAKE",
  privacyPolicyUrl: "FAKE-FAKE",
});

export function serverToClientGlobalProperties(
  globalPropertiesServer: GlobalPropertiesServer,
): GlobalPropertiesClient {
  return {
    publicName: globalPropertiesServer.publicName,
    description: globalPropertiesServer.description,
    universe: globalPropertiesServer.universe,
    hosting: globalPropertiesServer.hosting,
    env: globalPropertiesServer.env,
    instance: globalPropertiesServer.instance,
    version: globalPropertiesServer.version,
    authProvider: globalPropertiesServer.authProvider,
    telemetry: globalPropertiesServer.telemetry,
    crmBackend: globalPropertiesServer.crmBackend,
    commerceBackend: globalPropertiesServer.commerceBackend,
    notificationsBackend: globalPropertiesServer.notificationsBackend,
    locationResolver: globalPropertiesServer.locationResolver,
    hostedGlobalDomain: globalPropertiesServer.hostedGlobalWebUiUrl,
    communityUrl: globalPropertiesServer.communityUrl,
    termsOfServiceUrl: globalPropertiesServer.termsOfServiceUrl,
    privacyPolicyUrl: globalPropertiesServer.privacyPolicyUrl,
  };
}
