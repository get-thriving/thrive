import {
  type Contact,
  DocsHelpSubject,
  JupiterCommerceBackend,
  type Tag,
  UserFeature,
} from "@jupiter/webapi-client";
import {
  AdminPanelSettings as AdminPanelSettingsIcon,
  Settings,
} from "@mui/icons-material";
import AccountCircleIcon from "@mui/icons-material/AccountCircle";
import Logout from "@mui/icons-material/Logout";
import HandshakeOutlinedIcon from "@mui/icons-material/HandshakeOutlined";
import HelpCenterIcon from "@mui/icons-material/HelpCenter";
import SearchIcon from "@mui/icons-material/Search";
import PolicyIcon from "@mui/icons-material/Policy";
import ReceiptLongIcon from "@mui/icons-material/ReceiptLong";
import VpnKeyIcon from "@mui/icons-material/VpnKey";
import SportsEsportsIcon from "@mui/icons-material/SportsEsports";
import {
  Badge,
  Box,
  Divider,
  IconButton,
  ListItemIcon,
  ListItemText,
  Menu,
  MenuItem,
  useMediaQuery,
} from "@mui/material";
import { styled, useTheme } from "@mui/material/styles";
import type {
  LinksFunction,
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { data, Form, Link, useOutlet } from "react-router";
import { useContext, useEffect, useState } from "react";
import {
  isUserAdminAvailable,
  isUserFeatureAvailable,
} from "@jupiter/core/users/root";
import { CollaborationLink } from "@jupiter/core/infra/component/collaboration-link";
import { CommunityLink } from "@jupiter/core/infra/component/community-link";
import { DocsHelp } from "@jupiter/core/infra/component/docs-help";
import {
  ScoreSnackbarManager,
  useScoreActionSingleton,
} from "@jupiter/core/gamification/component/score-snackbar-manager";
import { StreakCelebration } from "@jupiter/core/gamification/component/streak-celebration";
import { StreakChip } from "@jupiter/core/gamification/component/streak-chip";
import { StreakMenuItem } from "@jupiter/core/gamification/component/streak-menu-item";
import { makeRootErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { WorkspaceContainer } from "@jupiter/core/infra/component/layout/workspace-container";
import {
  clearBrowserIdentity,
  tagBrowserWithIdentity,
  tagRequestWithIdentity,
} from "@jupiter/core/infra/telemetry/sentry/sentry-tags";
import { SmartAppBar } from "@jupiter/core/infra/component/smart-appbar";
import { ReleaseUpdateWidget } from "@jupiter/core/infra/component/release-update-widget";
import { SearchWidget } from "@jupiter/core/common/sub/search/components/search-widget";
import { LicenseBanner } from "@jupiter/core/licensing/components/license-banner";
import { UserAvatar } from "@jupiter/core/users/components/user-avatar";
import { PushAddressKeeper } from "@jupiter/core/notifications/components/push-address-keeper";
import { PushTapOpener } from "@jupiter/core/notifications/components/push-tap-opener";
import { NotificationsOffer } from "@jupiter/core/notifications/components/notifications-offer";
import { DeviceSeenKeeper } from "@jupiter/core/users/sub/device/components/device-seen-keeper";
import { loadDeviceCookie } from "@jupiter/core/users/sub/device/device-cookie.server";
import { registerDevice } from "@jupiter/core/users/sub/device/register-device.server";
import { NavigationProgress } from "@jupiter/core/infra/component/navigation-progress";
import { StrataColumnsShell } from "@jupiter/core/infra/component/layout/strata-columns-shell";
import { StrataRail } from "@jupiter/core/infra/component/shell/strata-rail";
import { StrataDrawer } from "@jupiter/core/infra/component/shell/strata-drawer";
import { StrataPhoneLead } from "@jupiter/core/infra/component/shell/strata-phone-lead";
import { DiscordMenuIcon } from "@jupiter/core/infra/component/discord-menu-icon";
import { ServiceLinksContext } from "@jupiter/core/infra/service-links-context";
import { StrataCommandBar } from "@jupiter/core/infra/component/shell/strata-command-bar";
import { StrataBreadcrumb } from "@jupiter/core/infra/component/shell/strata-breadcrumb";
import { StrataColumnMap } from "@jupiter/core/infra/component/shell/strata-column-map";
import { strataSize } from "@jupiter/core/infra/component/strata-tokens";
import { useExpandedRail } from "@jupiter/core/infra/component/use-expanded-rail";
import { Title } from "@jupiter/core/infra/component/title";
import { GlobalPropertiesContext } from "@jupiter/core/config-client";
import { useBigScreen } from "@jupiter/core/infra/component/use-big-screen";
import { TopLevelInfoProvider } from "@jupiter/core/infra/component/top-level-info-provider";
import { useLoaderDataSafeForAnimation } from "@jupiter/core/infra/component/use-loader-data-for-animation";
import { getLoggedInApiClient } from "@jupiter/core/infra/api-clients.server";

import { SERVICE_PROPERTIES } from "~/logic/config.server";
import { redirectForLifecycleState } from "~/routes/app/lifecycle/lifecycle-redirects.server";
import editorJsTweaks from "~/styles/editorjs-tweaks.css?url";

const WorkspaceAppBarTrailing = styled(Box)(({ theme }) => ({
  display: "flex",
  flexDirection: "row",
  alignItems: "center",
  flexShrink: 0,
  marginLeft: "auto",
  [theme.breakpoints.up("sm")]: {
    marginLeft: 0,
  },
}));

export const links: LinksFunction = () => [
  { rel: "stylesheet", href: editorJsTweaks },
];

// @secureFn
export async function loader({ request }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const response = await apiClient.application.loadTopLevelInfo({});

  if (!response.user || !response.user.verified || !response.workspace) {
    return redirectForLifecycleState(response);
  }

  // From here on, what fails in this request says who it hit.
  tagRequestWithIdentity({
    userId: String(response.user.ref_id),
    workspaceId: String(response.workspace.ref_id),
  });

  const [
    allTagsResponse,
    allContactsResponse,
    summariesResponse,
    deviceCookie,
  ] = await Promise.all([
    apiClient.tags.tagFind({
      allow_archived: false,
    }),
    apiClient.contacts.contactFind({
      allow_archived: false,
    }),
    apiClient.application.getSummaries({}),
    registerDevice(
      request,
      apiClient,
      response.user,
      SERVICE_PROPERTIES.sessionCookieSecure,
    ),
  ]);

  const payload = {
    userFeatureFlagControls: response.user_feature_flag_controls,
    workspaceFeatureFlagControls: response.workspace_feature_flag_controls,
    user: response.user,
    userAvatarUrl: response.user_avatar_url ?? undefined,
    userLinkedAuthMethods: response.user_linked_auth_methods,
    userScoreOverview: response.user_score_overview,
    userStreakOverview: response.user_streak_overview,
    access: response.access,
    workspace: response.workspace,
    allTags: allTagsResponse.tags as Array<Tag>,
    allContacts: allContactsResponse.contacts as Array<Contact>,
    collaborationCount:
      summariesResponse.access_invites.length +
      summariesResponse.access_requests.length,
    pushAddressMark: (await loadDeviceCookie(request)).pushed,
  };

  return data(
    payload,
    deviceCookie ? { headers: { "Set-Cookie": deviceCookie } } : undefined,
  );
}

export const shouldRevalidate: ShouldRevalidateFunction = ({
  nextUrl,
  formAction,
}) => {
  if (nextUrl.searchParams.has("invalidateTopLevel")) {
    return true;
  }
  // Refresh the collaboration badge after invite/request actions.
  return (
    (formAction?.includes("/core/collaboration") ||
      formAction?.includes("/core/access")) ??
    false
  );
};

// @secureFn
export default function Workspace() {
  const outlet = useOutlet();
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const isBigScreen = useBigScreen();
  // The phone's drawer starts closed whatever the first render took the screen
  // to be: a desktop browser is assumed wide until it is measured.
  const [showDrawer, setShowDrawer] = useState(false);
  // Big screens have an icon rail (ADR 0019), and the panels lay themselves
  // out as columns beside it.
  const theme = useTheme();
  // The wider rail is the user's choice, but it takes room the columns would
  // otherwise have, so it is only offered from the `lg` breakpoint up.
  const roomForExpandedRail = useMediaQuery(
    `(min-width: ${theme.breakpoints.values.lg}px)`,
  );
  const showRail = isBigScreen;
  // On a small screen there is one panel at a time, with its own top bar and a
  // drawer in place of the rail (ADR 0020).
  const strataPhone = !isBigScreen;
  const [railExpandedPreference, toggleRailExpanded] = useExpandedRail();
  const railExpanded = railExpandedPreference && roomForExpandedRail;
  const railWidth = railExpanded ? strataSize.railExpanded : strataSize.rail;
  const [searchOpen, setSearchOpen] = useState(false);
  const {
    scoreAction,
    score: latestScore,
    streakOverview: latestStreakOverview,
  } = useScoreActionSingleton();
  const streakOverview = latestStreakOverview ?? loaderData.userStreakOverview;
  const globalProperties = useContext(GlobalPropertiesContext);
  const serviceLinks = useContext(ServiceLinksContext);

  const [accountMenuAnchorEl, setAccountMenuAnchorEl] =
    useState<null | HTMLElement>(null);
  const accountMenuOpen = Boolean(accountMenuAnchorEl);
  const handleAccountMenuClick = (
    event: React.MouseEvent<HTMLButtonElement>,
  ) => {
    setAccountMenuAnchorEl(event.currentTarget);
  };
  const handleAccountMenuClose = () => {
    setAccountMenuAnchorEl(null);
  };

  const userRefId = loaderData.user.ref_id;
  const workspaceRefId = loaderData.workspace.ref_id;
  useEffect(() => {
    tagBrowserWithIdentity({
      userId: String(userRefId),
      workspaceId: String(workspaceRefId),
    });
    return clearBrowserIdentity;
  }, [userRefId, workspaceRefId]);

  // Checkout https://css-tricks.com/the-trick-to-viewport-units-on-mobile/
  // for reasoning.
  function updateOurOwnVh() {
    // First we get the viewport height and we multiple it by 1% to get a value for a vh unit
    const vh = window.innerHeight * 0.01;
    // Then we set the value in the --vh custom property to the root of the document
    document.documentElement.style.setProperty("--vh", `${vh}px`);
  }

  useEffect(() => {
    updateOurOwnVh();
    // We listen to the resize event
    window.addEventListener("resize", updateOurOwnVh);
    return () => {
      window.removeEventListener("resize", updateOurOwnVh);
    };
  }, []);

  return (
    <TopLevelInfoProvider
      user={loaderData.user}
      workspace={loaderData.workspace}
      userFeatureFlagControls={loaderData.userFeatureFlagControls}
      workspaceFeatureFlagControls={loaderData.workspaceFeatureFlagControls}
      userLinkedAuthMethods={loaderData.userLinkedAuthMethods}
      userScoreOverview={loaderData.userScoreOverview}
      access={loaderData.access}
    >
      <WorkspaceContainer>
        <StrataColumnsShell
          offsetLeft={showRail ? railWidth : 0}
          phone={strataPhone}
        >
          <SmartAppBar compact={strataPhone}>
            <NavigationProgress />

            {strataPhone && (
              <StrataPhoneLead onOpenDrawer={() => setShowDrawer(true)} />
            )}

            {showRail && (
              <>
                <Box sx={{ width: "9rem", flexShrink: 0, display: "flex" }}>
                  <Title hideOnSmallScreen />
                </Box>
                <StrataCommandBar onOpen={() => setSearchOpen(true)} />
                <Box sx={{ flex: 1, minWidth: 0, display: "flex", ml: 2 }}>
                  <StrataBreadcrumb />
                </Box>
                <StrataColumnMap />
              </>
            )}

            <WorkspaceAppBarTrailing>
              <SearchWidget
                allTags={loaderData.allTags}
                allContacts={loaderData.allContacts}
                open={searchOpen}
                onOpenChange={setSearchOpen}
                hideTrigger
              />

              {/* The progress reporter is off: to show it again, load its
                  token here with loadProgressReporterToken, and render
                  <ProgressReporter token={...} />. */}

              {strataPhone && (
                <IconButton
                  id="strata-phone-search"
                  size="large"
                  color="inherit"
                  aria-label="Search"
                  onClick={() => setSearchOpen(true)}
                >
                  <SearchIcon />
                </IconButton>
              )}

              {/* On a phone these three are in the account menu instead. */}
              {!strataPhone && (
                <>
                  <CollaborationLink count={loaderData.collaborationCount} />

                  <CommunityLink />

                  <DocsHelp
                    size="medium"
                    subject={DocsHelpSubject.ROOT}
                    theId="docs-help"
                  />
                </>
              )}

              {streakOverview && (
                <StreakChip
                  overview={streakOverview}
                  todayScore={
                    latestScore?.daily_total_score ??
                    loaderData.userScoreOverview?.daily_score.total_score ??
                    0
                  }
                  scoreAction={scoreAction}
                  phone={strataPhone}
                />
              )}

              <IconButton
                id="account-menu"
                aria-label="Account menu"
                aria-haspopup="menu"
                aria-expanded={accountMenuOpen}
                onClick={handleAccountMenuClick}
                size="large"
                color="inherit"
              >
                <UserAvatar
                  name={loaderData.user.name}
                  avatarUrl={loaderData.userAvatarUrl}
                  size="1.75rem"
                />
              </IconButton>
            </WorkspaceAppBarTrailing>

            <Menu
              id="basic-menu"
              anchorEl={accountMenuAnchorEl}
              open={accountMenuOpen}
              onClose={handleAccountMenuClose}
              slotProps={{
                list: {
                  "aria-labelledby": "basic-button",
                },
              }}
            >
              {streakOverview && (
                <StreakMenuItem
                  overview={streakOverview}
                  onClick={handleAccountMenuClose}
                />
              )}
              {isUserFeatureAvailable(
                loaderData.user,
                UserFeature.GAMIFICATION,
              ) && (
                <MenuItem
                  to="/app/workspace/gamification"
                  component={Link}
                  onClick={handleAccountMenuClose}
                >
                  <ListItemIcon>
                    <SportsEsportsIcon />
                  </ListItemIcon>
                  <ListItemText>
                    Today:{" "}
                    {latestScore
                      ? latestScore.daily_total_score
                      : loaderData.userScoreOverview?.daily_score.total_score}
                    <Divider orientation="vertical" flexItem />
                    Week:{" "}
                    {latestScore
                      ? latestScore.weekly_total_score
                      : loaderData.userScoreOverview?.weekly_score.total_score}
                  </ListItemText>
                  <Divider />
                </MenuItem>
              )}
              {strataPhone && [
                <MenuItem
                  key="collaboration"
                  id="collaboration-link"
                  to="/app/workspace/core/collaboration"
                  component={Link}
                  onClick={handleAccountMenuClose}
                >
                  <ListItemIcon>
                    <Badge
                      badgeContent={loaderData.collaborationCount}
                      color="error"
                      max={99}
                    >
                      <HandshakeOutlinedIcon />
                    </Badge>
                  </ListItemIcon>
                  <ListItemText>Collaboration</ListItemText>
                </MenuItem>,
                <MenuItem
                  key="community"
                  component={"a"}
                  href={globalProperties.communityUrl}
                  target="_blank"
                >
                  <ListItemIcon>
                    <DiscordMenuIcon />
                  </ListItemIcon>
                  <ListItemText>Community</ListItemText>
                </MenuItem>,
                <MenuItem
                  key="help"
                  id="docs-help"
                  component={"a"}
                  href={serviceLinks.docsUrl}
                  target="_blank"
                >
                  <ListItemIcon>
                    <HelpCenterIcon />
                  </ListItemIcon>
                  <ListItemText>Help</ListItemText>
                </MenuItem>,
                <Divider key="phone-links-divider" />,
              ]}
              <MenuItem
                id="account"
                to="/app/workspace/account"
                component={Link}
                onClick={handleAccountMenuClose}
              >
                <ListItemIcon>
                  <AccountCircleIcon />
                </ListItemIcon>
                <ListItemText>Account</ListItemText>
              </MenuItem>
              <MenuItem
                id="access"
                to="/app/workspace/access"
                component={Link}
                onClick={handleAccountMenuClose}
              >
                <ListItemIcon>
                  <VpnKeyIcon />
                </ListItemIcon>
                <ListItemText>Access</ListItemText>
              </MenuItem>
              <MenuItem
                id="settings"
                to="/app/workspace/settings"
                component={Link}
                onClick={handleAccountMenuClose}
              >
                <ListItemIcon>
                  <Settings />
                </ListItemIcon>
                <ListItemText>Settings</ListItemText>
              </MenuItem>
              {globalProperties.commerceBackend ===
                JupiterCommerceBackend.STRIPE && (
                <MenuItem
                  id="billing"
                  to="/app/workspace/billing"
                  component={Link}
                  onClick={handleAccountMenuClose}
                >
                  <ListItemIcon>
                    <ReceiptLongIcon />
                  </ListItemIcon>
                  <ListItemText>Billing</ListItemText>
                </MenuItem>
              )}
              {isUserAdminAvailable(loaderData.user, globalProperties) && (
                <MenuItem
                  id="admin"
                  to="/app/workspace/admin"
                  component={Link}
                  onClick={handleAccountMenuClose}
                >
                  <ListItemIcon>
                    <AdminPanelSettingsIcon />
                  </ListItemIcon>
                  <ListItemText>Admin</ListItemText>
                </MenuItem>
              )}
              <Divider />
              <MenuItem
                component={"a"}
                href={globalProperties.termsOfServiceUrl}
                target="_blank"
              >
                <ListItemIcon>
                  <PolicyIcon />
                </ListItemIcon>
                <ListItemText>Terms of Service</ListItemText>
              </MenuItem>
              <MenuItem
                component={"a"}
                href={globalProperties.privacyPolicyUrl}
                target="_blank"
              >
                <ListItemIcon>
                  <PolicyIcon />
                </ListItemIcon>
                <ListItemText>Privacy Policy</ListItemText>
              </MenuItem>
              <Divider />
              <MenuItem
                id="logout"
                component="button"
                type="submit"
                form="logout-form"
                sx={{ width: "100%" }}
                onClick={handleAccountMenuClose}
              >
                <ListItemIcon>
                  <Logout />
                </ListItemIcon>
                <ListItemText>Logout</ListItemText>
              </MenuItem>
            </Menu>
            {/* Signing out changes things, so it is a post (and so another
                site can't sign a person out with a link). The form is out of
                the menu, whose items have to be its own children. */}
            <Form
              id="logout-form"
              method="post"
              action="/app/lifecycle/logout"
              reloadDocument
              hidden
            />
          </SmartAppBar>

          {showRail && (
            <StrataRail
              expanded={railExpanded}
              canExpand={roomForExpandedRail}
              onToggleExpanded={toggleRailExpanded}
            />
          )}

          {strataPhone && (
            <StrataDrawer
              open={showDrawer}
              onClose={() => setShowDrawer(false)}
            />
          )}

          {outlet}

          <ScoreSnackbarManager scoreAction={scoreAction} />
          <StreakCelebration scoreAction={scoreAction} />
          <NotificationsOffer scoreAction={scoreAction} />
          <DeviceSeenKeeper timezone={loaderData.user.timezone} />
          <PushAddressKeeper
            userRefId={userRefId}
            lastMark={loaderData.pushAddressMark}
          />
          <PushTapOpener />
          <LicenseBanner />
          <ReleaseUpdateWidget />
        </StrataColumnsShell>
      </WorkspaceContainer>
    </TopLevelInfoProvider>
  );
}

export const ErrorBoundary = makeRootErrorBoundary({
  error: () => `There was an error loading the workspace! Please try again!`,
});
