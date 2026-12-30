import {
  ColorScheme,
  JupiterAuthProvider,
  KeyboardAction,
  UserAuthMethod,
  UserFeature,
} from "@jupiter/webapi-client";
import {
  Alert,
  Autocomplete,
  Box,
  Button,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  FormControl,
  FormControlLabel,
  FormHelperText,
  InputAdornment,
  InputLabel,
  MenuItem,
  OutlinedInput,
  Select,
  Switch,
  Stack,
  TextField,
  Typography,
} from "@mui/material";
import type {
  ActionFunctionArgs,
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import {
  Link,
  redirect,
  redirectDocument,
  useActionData,
  useNavigation,
  useSearchParams,
  useSubmit,
} from "react-router";
import { useContext, useEffect, useState } from "react";
import { z } from "zod";
import { parseForm, parseQuery } from "zodix";
import { UserFeatureFlagsEditor } from "@jupiter/core/workspaces/component/feature-flags-editor";
import { makeTrunkErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { GlobalError } from "@jupiter/core/infra/component/errors";
import { NestedOutlet } from "@jupiter/core/infra/component/layout/nested-outlet";
import { EntityPanel } from "@jupiter/core/infra/component/layout/entity-panel";
import { DisplayType } from "@jupiter/core/infra/component/use-nested-entities";
import { autocompleteSingleLineSx } from "@jupiter/core/common/component/autocomplete";
import { InlineRowField } from "@jupiter/core/infra/component/inline-row";
import {
  InlineTextRow,
  needsText,
} from "@jupiter/core/infra/component/inline-text-row";
import { useInlineRow } from "@jupiter/core/infra/component/use-inline-row";
import { GlobalPropertiesContext } from "@jupiter/core/config-client";
import { TopLevelInfoContext } from "@jupiter/core/infra/top-level-context";
import { isUserAdminAvailable } from "@jupiter/core/users/root";
import {
  ActionSingle,
  SectionActions,
} from "@jupiter/core/infra/component/section-actions";
import { StrataSection } from "@jupiter/core/infra/component/strata-section";
import { UserAuthMethodTag } from "@jupiter/core/auth/component/user-auth-method-tag";
import { authMethodName } from "@jupiter/core/auth/auth-method";
import { AvatarPicker } from "@jupiter/core/users/components/avatar-picker";
import { NotificationChoices } from "@jupiter/core/notifications/components/notification-choices";
import { TurnOnNotifications } from "@jupiter/core/notifications/components/turn-on-notifications";
import { isNotified } from "@jupiter/core/notifications/is-notified";
import { loadNotifications } from "@jupiter/core/notifications/load-notifications.server";
import { pushOffering } from "@jupiter/core/notifications/push-offering";
import { DeviceList } from "@jupiter/core/users/sub/device/components/device-list";
import { currentDeviceId } from "@jupiter/core/users/sub/device/register-device.server";
import { KeyBindingsEditor } from "@jupiter/core/users/components/key-bindings-editor";
import { DEFAULT_KEY_BINDINGS } from "@jupiter/core/infra/strata/strata-key-defaults";
import { strataKeyBindingsFrom } from "@jupiter/core/infra/strata/strata-key-bindings";
import { handleActionApiError } from "@jupiter/core/infra/errors.server";
import { useLoaderDataSafeForAnimation } from "@jupiter/core/infra/component/use-loader-data-for-animation";
import { standardShouldRevalidate } from "@jupiter/core/infra/should-revalidate";
import { noErrorNoData } from "@jupiter/core/infra/action-result";
import { getLoggedInApiClient } from "@jupiter/core/infra/api-clients.server";
import type { NativeSignInCode } from "@jupiter/core/auth/component/lifecycle-oauth-provider-buttons";

import { useOAuthProviderButtonProps } from "~/logic/native-sign-in";

// Each row of the inline editor (ADR 0029).
const RowFormSchema = z.discriminatedUnion("row", [
  z.object({ row: z.literal("name"), name: z.string() }),
  z.object({ row: z.literal("timezone"), timezone: z.string() }),
  z.object({
    row: z.literal("color-scheme"),
    colorScheme: z.nativeEnum(ColorScheme),
  }),
  z.object({
    row: z.literal("expanded-rail"),
    useExpandedRail: z.enum(["true", "false"]),
  }),
  // Whether they get a kind of nudge, and when (ADR 0032).
  z.object({
    row: z.enum(["habits-of-the-day", "streak-last-call"]),
    isOn: z.enum(["true", "false"]),
  }),
  z.object({ row: z.literal("habits-of-the-day-time"), time: z.string() }),
  z.object({ row: z.literal("streak-last-call-time"), time: z.string() }),
]);

const UpdateFormSchema = z.discriminatedUnion("intent", [
  z.object({
    intent: z.literal("change-feature-flags"),
    featureFlags: z
      .nativeEnum(UserFeature)
      .optional()
      .or(z.array(z.nativeEnum(UserFeature)))
      .transform((v) => (v ? (Array.isArray(v) ? v : [v]) : [])),
  }),
  // The rail's own toggle, sent from any page by a fetcher.
  z.object({
    intent: z.literal("set-expanded-rail"),
    useExpandedRail: z.enum(["true", "false"]),
  }),
  // The keys come as one JSON object, with a key for every action: the WebAPI
  // checks that, and that no two actions share a key.
  z.object({
    intent: z.literal("set-key-bindings"),
    keyBindings: z
      .string()
      .transform((v) => z.record(z.string()).parse(JSON.parse(v))),
  }),
  z.object({ intent: z.literal("reset-key-bindings") }),
  z.object({
    intent: z.literal("reset-key-binding"),
    action: z.nativeEnum(KeyboardAction),
  }),
  // The picture itself is not in here: `parseForm` turns anything that is not a
  // string into JSON, which a file does not survive. The action reads it.
  z.object({ intent: z.literal("upload-avatar") }),
  z.object({ intent: z.literal("clear-avatar") }),
  z.object({ intent: z.literal("unlink-local") }),
  z.object({ intent: z.literal("unlink-google") }),
  z.object({ intent: z.literal("unlink-apple") }),
  z.object({
    intent: z.literal("close-account"),
  }),
]);

const QuerySchema = z.object({
  linkError: z.string().optional(),
});

export const handle = {
  displayType: DisplayType.TRUNK,
  label: "Account",
};

export async function loader({ request }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const [result, webUiSettingsResult, devicesResult, deviceId, notifications] =
    await Promise.all([
      apiClient.users.userLoad({}),
      apiClient.users.webUiSettingsLoad({}),
      apiClient.users.deviceFind({}),
      currentDeviceId(request),
      loadNotifications(apiClient),
    ]);

  return {
    user: result.user,
    avatarUrl: result.user_avatar_url,
    webUiSettings: webUiSettingsResult.web_ui_settings,
    devices: devicesResult.devices,
    currentDeviceId: deviceId,
    // Null on an instance that sends none.
    notifications: notifications && {
      settings: notifications.notification_settings,
      offering: pushOffering(notifications),
      notifiedDeviceRefIds: notifications.devices
        .filter(isNotified)
        .map((device) => device.device_ref_id),
    },
  };
}

export async function action({ request }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const intent = (await request.clone().formData()).get("intent");

  // A row saves alone, and then the app loads again, as the rest of the app
  // shows these too: from the top for the name, the time zone and the rail,
  // and the whole document for the colours.
  if (intent === "row") {
    try {
      const row = await parseForm(request, RowFormSchema);
      switch (row.row) {
        case "name":
        case "timezone":
          await apiClient.users.userUpdate({
            name:
              row.row === "name"
                ? { should_change: true, value: row.name }
                : { should_change: false },
            timezone:
              row.row === "timezone"
                ? { should_change: true, value: row.timezone }
                : { should_change: false },
          });
          return redirect(`/app/workspace/account?invalidateTopLevel=true`);

        case "color-scheme":
          await apiClient.users.webUiSettingsUpdate({
            color_scheme: { should_change: true, value: row.colorScheme },
            use_expanded_rail: { should_change: false },
            key_bindings: { should_change: false },
          });
          return redirectDocument(`/app/workspace/account`);

        case "expanded-rail":
          await apiClient.users.webUiSettingsUpdate({
            color_scheme: { should_change: false },
            use_expanded_rail: {
              should_change: true,
              value: row.useExpandedRail === "true",
            },
            key_bindings: { should_change: false },
          });
          return redirect(`/app/workspace/account?invalidateTopLevel=true`);

        case "habits-of-the-day":
        case "streak-last-call":
          await apiClient.application.notificationSettingsUpdate({
            wants_habits_of_the_day:
              row.row === "habits-of-the-day"
                ? { should_change: true, value: row.isOn === "true" }
                : { should_change: false },
            wants_streak_last_call:
              row.row === "streak-last-call"
                ? { should_change: true, value: row.isOn === "true" }
                : { should_change: false },
            habits_of_the_day_time: { should_change: false },
            streak_last_call_time: { should_change: false },
          });
          return noErrorNoData();

        case "habits-of-the-day-time":
        case "streak-last-call-time":
          await apiClient.application.notificationSettingsUpdate({
            wants_habits_of_the_day: { should_change: false },
            wants_streak_last_call: { should_change: false },
            habits_of_the_day_time:
              row.row === "habits-of-the-day-time"
                ? { should_change: true, value: row.time }
                : { should_change: false },
            streak_last_call_time:
              row.row === "streak-last-call-time"
                ? { should_change: true, value: row.time }
                : { should_change: false },
          });
          return noErrorNoData();
      }
    } catch (error) {
      return handleActionApiError(error);
    }
  }

  const form = await parseForm(request, UpdateFormSchema);

  // We do a hard redirect for all actions here, because changing these
  // vary basic properties of the properties, most assuredly will
  // modify topLevelInfo which will need to invalidate all the
  // routes. Since there's some caching over there, we take this
  // simple approach.

  try {
    switch (form.intent) {
      case "unlink-local": {
        await apiClient.application.unlinkAuthMethod({
          auth_method: UserAuthMethod.LOCAL,
        });

        return redirect(`/app/workspace/account?invalidateTopLevel=true`);
      }

      case "unlink-google": {
        await apiClient.application.unlinkAuthMethod({
          auth_method: UserAuthMethod.GOOGLE,
        });

        return redirect(`/app/workspace/account?invalidateTopLevel=true`);
      }

      case "unlink-apple": {
        await apiClient.application.unlinkAuthMethod({
          auth_method: UserAuthMethod.APPLE,
        });

        return redirect(`/app/workspace/account?invalidateTopLevel=true`);
      }

      case "upload-avatar": {
        const picture = (await request.clone().formData()).get("picture");
        if (!(picture instanceof File)) {
          throw new Response("Bad Request", { status: 400 });
        }

        // The WebAPI speaks JSON, which has no bytes.
        const content = Buffer.from(await picture.arrayBuffer());
        await apiClient.users.userAvatarUpload({
          image_base64: content.toString("base64"),
        });

        return redirect(`/app/workspace/account?invalidateTopLevel=true`);
      }

      case "clear-avatar": {
        await apiClient.users.userAvatarClear({});

        return redirect(`/app/workspace/account?invalidateTopLevel=true`);
      }

      case "change-feature-flags": {
        await apiClient.users.userChangeFeatureFlags({
          feature_flags: form.featureFlags,
        });

        return redirect(`/app/workspace/account?invalidateTopLevel=true`);
      }

      case "set-expanded-rail": {
        await apiClient.users.webUiSettingsUpdate({
          color_scheme: { should_change: false },
          use_expanded_rail: {
            should_change: true,
            value: form.useExpandedRail === "true",
          },
          key_bindings: { should_change: false },
        });

        // No redirect: the rail already shows the new state.
        return new Response(null, { status: 204 });
      }

      case "set-key-bindings": {
        await apiClient.users.webUiSettingsUpdate({
          color_scheme: { should_change: false },
          use_expanded_rail: { should_change: false },
          key_bindings: { should_change: true, value: form.keyBindings },
        });

        // The root loader holds the keys, and every page listens to them.
        return redirect(`/app/workspace/account?invalidateTopLevel=true`);
      }

      case "reset-key-bindings": {
        await apiClient.users.webUiSettingsResetKeyBindings({});

        return redirect(`/app/workspace/account?invalidateTopLevel=true`);
      }

      case "reset-key-binding": {
        const settings = await apiClient.users.webUiSettingsLoad({});
        await apiClient.users.webUiSettingsUpdate({
          color_scheme: { should_change: false },
          use_expanded_rail: { should_change: false },
          key_bindings: {
            should_change: true,
            value: {
              ...strataKeyBindingsFrom(settings.web_ui_settings.key_bindings),
              [form.action]: DEFAULT_KEY_BINDINGS[form.action],
            },
          },
        });

        return redirect(`/app/workspace/account?invalidateTopLevel=true`);
      }

      case "close-account": {
        await apiClient.application.closeAccount({});

        return redirectDocument(`/app/lifecycle/init/local/create-user`);
      }
    }
  } catch (error) {
    return handleActionApiError(error);
  }
}

// eslint-disable-next-line @typescript-eslint/no-explicit-any
const ALL_TIMEZONES: string[] = (Intl as any).supportedValuesOf("timeZone");

const LINK_PATHS: Partial<Record<UserAuthMethod, string>> = {
  [UserAuthMethod.GOOGLE]: "/app/lifecycle/link/google/prepare",
  [UserAuthMethod.APPLE]: "/app/lifecycle/link/apple/prepare",
};

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export default function Account() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const actionData = useActionData<typeof action>();
  const navigation = useNavigation();

  const globalProperties = useContext(GlobalPropertiesContext);
  const topLevelInfo = useContext(TopLevelInfoContext);

  const inputsEnabled = navigation.state === "idle";
  // An admin is not allowed to close their account, which the server enforces.
  const canCloseAccount = !isUserAdminAvailable(
    topLevelInfo.user,
    globalProperties,
  );

  const [showCloseAccountDialog, setShowCloseAccountDialog] = useState(false);

  const rowAction = "/app/workspace/account";
  const currentDevice = loaderData.devices.find(
    (device) => device.device_id === loaderData.currentDeviceId,
  );
  const canTurnOnHere =
    currentDevice !== undefined &&
    !loaderData.notifications?.notifiedDeviceRefIds.includes(
      currentDevice.ref_id,
    );
  const timezone = useInlineRow({
    action: rowAction,
    row: "timezone",
    saved: loaderData.user.timezone ?? "",
    toFields: (value: string) => ({ timezone: value }),
  });
  // The browser's time zone is a guess for someone who has none yet, shown
  // and not saved: a time zone already chosen stays where it is.
  const [guessedTimezone, setGuessedTimezone] = useState("Europe/London");
  useEffect(() => {
    setGuessedTimezone(Intl.DateTimeFormat().resolvedOptions().timeZone);
  }, []);
  const colorScheme = useInlineRow({
    action: rowAction,
    row: "color-scheme",
    saved: loaderData.webUiSettings.color_scheme,
    toFields: (value: ColorScheme) => ({ colorScheme: value }),
  });
  const expandedRail = useInlineRow({
    action: rowAction,
    row: "expanded-rail",
    saved: loaderData.webUiSettings.use_expanded_rail,
    toFields: (value: boolean) => ({
      useExpandedRail: value ? "true" : "false",
    }),
  });

  const [queryRaw] = useSearchParams();
  const query = parseQuery(queryRaw, QuerySchema);
  const submit = useSubmit();
  const oauthButtonProps = useOAuthProviderButtonProps();
  const [nativeError, setNativeError] = useState<string | null>(null);

  const linked = topLevelInfo.userLinkedAuthMethods;
  const providersEnabled =
    globalProperties.authProvider === JupiterAuthProvider.LOCAL_GOOGLE_APPLE;
  // The redirect flow leaves the app for the system browser, so the mobile
  // shell links through its SDKs instead.
  const nativeSignIn = oauthButtonProps.nativeSignIn;
  const canLinkProviders = providersEnabled && !oauthButtonProps.disabled;
  const methods = providersEnabled
    ? [UserAuthMethod.LOCAL, UserAuthMethod.GOOGLE, UserAuthMethod.APPLE]
    : [UserAuthMethod.LOCAL];

  async function linkNatively(
    method: UserAuthMethod,
    signIn: () => Promise<NativeSignInCode | null>,
  ) {
    setNativeError(null);

    try {
      const signedIn = await signIn();
      if (signedIn !== null) {
        submit(
          signedIn.userJson === null
            ? { code: signedIn.code }
            : { code: signedIn.code, user: signedIn.userJson },
          { method: "post", action: `/app/lifecycle/link/${method}/native` },
        );
      }
    } catch (err) {
      console.error(`Native ${method} link failed`, err);
      setNativeError("Could not link. Please try again.");
    }
  }

  // The mobile app's own sign in for a method, when it has one.
  function nativeSignInFor(method: UserAuthMethod) {
    switch (method) {
      case UserAuthMethod.GOOGLE:
        return nativeSignIn?.signInWithGoogle ?? null;
      case UserAuthMethod.APPLE:
        return nativeSignIn?.signInWithApple ?? null;
      default:
        return null;
    }
  }

  return (
    <EntityPanel
      kind="trunk"
      sectionsPanelId="account"
      title="Account"
      key={`account/${loaderData.user.version}`}
      returnLocation="/app/workspace"
    >
      <GlobalError actionResult={actionData} />

      <StrataSection
        id="picture-section"
        title="Picture"
        actions={
          loaderData.user.avatar_image_ref_id ? (
            <SectionActions
              id="picture-actions"
              topLevelInfo={topLevelInfo}
              inputsEnabled={inputsEnabled}
              actions={[
                ActionSingle({
                  id: "remove-avatar",
                  text: "Remove picture",
                  value: "clear-avatar",
                }),
              ]}
            />
          ) : undefined
        }
      >
        <AvatarPicker
          name={loaderData.user.name}
          avatarUrl={loaderData.avatarUrl}
          inputsEnabled={inputsEnabled}
        />
      </StrataSection>

      <StrataSection id="account-section" fixed title="Account">
        <FormControl fullWidth>
          <InputLabel htmlFor="emailAddress-input" id="emailAddress">
            Your Email Address
          </InputLabel>
          <OutlinedInput
            id="emailAddress-input"
            type="email"
            autoComplete="email"
            label="Your Email Address"
            name="emailAddress"
            disabled={true}
            defaultValue={loaderData.user.email_address ?? ""}
            endAdornment={
              <InputAdornment position="end">
                <UserAuthMethodTag
                  authMethod={loaderData.user.auth_sign_up_method}
                />
              </InputAdornment>
            }
          />
        </FormControl>

        <InlineTextRow
          action={rowAction}
          row="name"
          field="name"
          label="Your Name"
          saved={loaderData.user.name ?? ""}
          inputsEnabled={inputsEnabled}
          validate={needsText("You need a name")}
        />
        <InlineRowField id="timezone" label="Your Timezone" row={timezone}>
          <Autocomplete
            id="timezone"
            options={ALL_TIMEZONES}
            readOnly={!inputsEnabled}
            sx={autocompleteSingleLineSx}
            value={timezone.value || guessedTimezone}
            onChange={(_event, value) => timezone.commit(value)}
            disableClearable={true}
            renderInput={(params) => (
              <TextField
                {...params}
                name="timezone"
                autoComplete="off"
                slotProps={{
                  ...params.slotProps,
                  htmlInput: {
                    ...params.slotProps.htmlInput,
                    "aria-label": "Your Timezone",
                  },
                }}
              />
            )}
          />
        </InlineRowField>
      </StrataSection>

      <StrataSection id="sign-in-methods-section" title="Sign-in Methods">
        {query.linkError && <Alert severity="warning">{query.linkError}</Alert>}
        {nativeError && <Alert severity="error">{nativeError}</Alert>}
        {/* A div, since the tag is a chip and a paragraph cannot hold one: the
                browser reshuffles the markup and hydration then fails. */}
        <Typography variant="body2" component="div">
          You can sign in with any of the methods linked here. Your account was
          created with{" "}
          <UserAuthMethodTag authMethod={loaderData.user.auth_sign_up_method} />
          .
        </Typography>
        {methods.map((method) => {
          const isLinked = linked.includes(method);
          const linkPath = LINK_PATHS[method];
          const nativeSignInWith = nativeSignInFor(method);
          return (
            <Stack
              key={method}
              direction="row"
              spacing={1.25}
              sx={{ alignItems: "center", justifyContent: "space-between" }}
            >
              <Typography>
                {authMethodName(method)} {isLinked ? "(linked)" : ""}
              </Typography>
              {isLinked ? (
                <Stack direction="row" spacing={1}>
                  {method === UserAuthMethod.LOCAL && (
                    <Button
                      component={Link}
                      to="/app/workspace/account/password"
                      disabled={!inputsEnabled}
                    >
                      Change Password
                    </Button>
                  )}
                  <Button
                    type="submit"
                    name="intent"
                    value={`unlink-${method}`}
                    color="warning"
                    disabled={!inputsEnabled || linked.length <= 1}
                  >
                    Unlink
                  </Button>
                </Stack>
              ) : method === UserAuthMethod.LOCAL ? (
                <Button
                  component={Link}
                  to="/app/workspace/account/password"
                  disabled={!inputsEnabled}
                >
                  Link
                </Button>
              ) : linkPath !== undefined &&
                canLinkProviders &&
                nativeSignIn !== undefined ? (
                nativeSignInWith !== null && (
                  <Button
                    type="button"
                    disabled={!inputsEnabled}
                    onClick={() => linkNatively(method, nativeSignInWith)}
                  >
                    Link
                  </Button>
                )
              ) : linkPath !== undefined && canLinkProviders ? (
                <Button
                  component={Link}
                  to={linkPath}
                  reloadDocument
                  disabled={!inputsEnabled}
                >
                  Link
                </Button>
              ) : null}
            </Stack>
          );
        })}
      </StrataSection>

      <StrataSection
        id="devices-section"
        title="Your Devices"
        summary={`${loaderData.devices.length}`}
      >
        <DeviceList
          devices={loaderData.devices}
          currentDeviceId={loaderData.currentDeviceId}
          notifiedDeviceRefIds={loaderData.notifications?.notifiedDeviceRefIds}
        />
      </StrataSection>

      {loaderData.notifications && (
        <StrataSection id="notifications-section" title="Notifications">
          <Typography variant="body2">
            A nudge or two in the evening, at the times below in your time zone.
            What you choose here goes for all of your devices. To turn
            notifications on or off for one of them, open it under Your Devices.
          </Typography>
          {canTurnOnHere && (
            <Box>
              <TurnOnNotifications
                offering={loaderData.notifications.offering}
              />
            </Box>
          )}
          <NotificationChoices
            action={rowAction}
            settings={loaderData.notifications.settings}
            inputsEnabled={inputsEnabled}
          />
        </StrataSection>
      )}

      <StrataSection
        id="feature-flags-section"
        title="Feature Flags"
        actions={
          <SectionActions
            id="feature-flags-actions"
            topLevelInfo={topLevelInfo}
            inputsEnabled={inputsEnabled}
            actions={[
              ActionSingle({
                text: "Change Feature Flags",
                value: "change-feature-flags",
                highlight: true,
              }),
            ]}
          />
        }
      >
        <GlobalError intent="change-feature-flags" actionResult={actionData} />
        <UserFeatureFlagsEditor
          name="featureFlags"
          inputsEnabled={inputsEnabled}
          featureFlagsControls={topLevelInfo.userFeatureFlagControls}
          defaultFeatureFlags={loaderData.user.feature_flags}
          hosting={globalProperties.hosting}
        />
      </StrataSection>

      <StrataSection id="appearance-section" title="Appearance">
        <Stack
          direction="row"
          spacing={2}
          useFlexGap
          sx={{ flexWrap: "wrap", alignItems: "flex-start" }}
        >
          <Box sx={{ flex: "1 1 12rem" }}>
            <InlineRowField
              id="color-scheme"
              label="Color scheme"
              row={colorScheme}
            >
              <FormControl fullWidth disabled={!inputsEnabled}>
                <Select
                  labelId="inline-row-color-scheme-label"
                  id="color-scheme"
                  name="colorScheme"
                  value={colorScheme.value}
                  onChange={(e) =>
                    colorScheme.commit(e.target.value as ColorScheme)
                  }
                >
                  <MenuItem value={ColorScheme.SYSTEM}>
                    Same as the device
                  </MenuItem>
                  <MenuItem value={ColorScheme.LIGHT}>Light</MenuItem>
                  <MenuItem value={ColorScheme.DARK}>Dark</MenuItem>
                </Select>
                <FormHelperText>
                  Light or dark, or whichever the device is set to.
                </FormHelperText>
              </FormControl>
            </InlineRowField>
          </Box>
          <Box sx={{ flex: "1 1 12rem" }}>
            <InlineRowField
              id="expanded-rail"
              label="Expanded sidebar"
              row={expandedRail}
            >
              <FormControl fullWidth>
                <FormControlLabel
                  control={
                    <Switch
                      name="useExpandedRail"
                      disabled={!inputsEnabled}
                      checked={expandedRail.value}
                      onChange={(e) => expandedRail.commit(e.target.checked)}
                    />
                  }
                  label="Expanded sidebar"
                />
                <FormHelperText>
                  Shows labels beside the icons on the sidebar, on wide windows.
                </FormHelperText>
              </FormControl>
            </InlineRowField>
          </Box>
        </Stack>
      </StrataSection>

      <StrataSection
        id="keys-section"
        title="Keys"
        items={1}
        split={{ size: 2, grow: true }}
      >
        <KeyBindingsEditor
          bindings={strataKeyBindingsFrom(
            loaderData.webUiSettings.key_bindings,
          )}
          inputsEnabled={inputsEnabled}
        />
      </StrataSection>

      <StrataSection id="dangerous-section" title="Dangerous">
        <GlobalError intent="close-account" actionResult={actionData} />
        <Dialog
          onClose={() => setShowCloseAccountDialog(false)}
          open={showCloseAccountDialog}
          disablePortal
        >
          <DialogTitle>Are You Sure?</DialogTitle>
          <DialogContent>
            <Typography variant="body1">
              Are you sure you want to close your account? This action is
              irreversible.
            </Typography>
          </DialogContent>
          <DialogActions>
            <Button
              id="close-account"
              variant="contained"
              disabled={!inputsEnabled}
              type="submit"
              name="intent"
              value="close-account"
              color="error"
            >
              Close Account
            </Button>
          </DialogActions>
        </Dialog>

        {canCloseAccount ? (
          <Box>
            <Button
              id="close-account-initialize"
              variant="contained"
              disabled={!inputsEnabled}
              onClick={() => setShowCloseAccountDialog(true)}
              color="error"
            >
              Close Account
            </Button>
          </Box>
        ) : (
          <Typography id="close-account-admin-note" variant="body1">
            You are an admin of this instance, and admins can&apos;t close their
            account.
          </Typography>
        )}
      </StrataSection>

      <NestedOutlet />
    </EntityPanel>
  );
}

export const ErrorBoundary = makeTrunkErrorBoundary("/app/workspace", {
  error: () => `There was an error updating the account! Please try again!`,
});
