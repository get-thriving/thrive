import { InviteStatus, UserRole } from "@jupiter/webapi-client";
import { Typography } from "@mui/material";
import type {
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { useContext } from "react";
import { z } from "zod";
import { TimeDiffTag } from "@jupiter/core/common/component/time-diff-tag";
import {
  CardBottomRightChipStack,
  SlimChip,
} from "@jupiter/core/infra/component/chips";
import {
  EntityCard,
  EntityLink,
} from "@jupiter/core/infra/component/entity-card";
import { EntityStack } from "@jupiter/core/infra/component/entity-stack";
import { makeBranchErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { EntityPanel } from "@jupiter/core/infra/component/layout/entity-panel";
import { NestedOutlet } from "@jupiter/core/infra/component/layout/nested-outlet";
import { NestingAwareBlock } from "@jupiter/core/infra/component/layout/nesting-aware-block";
import {
  NavSingle,
  SectionActions,
} from "@jupiter/core/infra/component/section-actions";
import { DisplayType } from "@jupiter/core/infra/component/use-nested-entities";
import { useLoaderDataSafeForAnimation } from "@jupiter/core/infra/component/use-loader-data-for-animation";
import { handleLoaderApiError } from "@jupiter/core/infra/errors.server";
import { standardShouldRevalidate } from "@jupiter/core/infra/should-revalidate";
import { getLoggedInApiClient } from "@jupiter/core/infra/api-clients.server";
import { TopLevelInfoContext } from "@jupiter/core/infra/top-level-context";
import { inviteStatusName } from "@jupiter/core/admin/invite-status";
import { userRoleName } from "@jupiter/core/users/user-role";

export const handle = {
  displayType: DisplayType.BRANCH,
  label: "Users",
};

export async function loader({ request }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);

  try {
    const [usersResult, invitesResult, licenseInfo] = await Promise.all([
      apiClient.admin.adminFindUsers({}),
      apiClient.admin.adminFindInvites({}),
      apiClient.admin.adminLoadLicenseInfo({}),
    ]);
    return {
      users: usersResult.users,
      invites: invitesResult.invites,
      seatsUsed: licenseInfo.seats_used,
      seats: licenseInfo.access.seats ?? licenseInfo.current?.seats ?? null,
    };
  } catch (error) {
    handleLoaderApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export default function AdminUsers() {
  const { users, invites, seatsUsed, seats } =
    useLoaderDataSafeForAnimation<typeof loader>();
  const topLevelInfo = useContext(TopLevelInfoContext);

  return (
    <EntityPanel
      kind="branch"
      key="admin/users"
      sectionsPanelId="admin-users"
      showPosition={false}
      count={users.length}
      returnLocation="/app/workspace/admin"
      actions={
        <SectionActions
          id="admin-users"
          topLevelInfo={topLevelInfo}
          inputsEnabled={true}
          actions={[
            NavSingle({
              id: "admin-invite-user",
              text: "Invite",
              link: "/app/workspace/admin/users/invite",
            }),
          ]}
        />
      }
    >
      <NestingAwareBlock>
        <Typography
          id="admin-seats"
          variant="body2"
          sx={{ marginBottom: "0.75rem" }}
        >
          {seats === null
            ? `${seatsUsed} seats used`
            : `${seatsUsed} of ${seats} seats used`}
          , by users and pending invites.
        </Typography>

        <EntityStack>
          {users.map((user) => (
            <EntityCard
              key={user.ref_id}
              entityId={`admin-user-${user.ref_id}`}
            >
              <EntityLink to={`/app/workspace/admin/users/${user.ref_id}`}>
                {user.name} ({user.email_address})
                <TimeDiffTag
                  today={topLevelInfo.today}
                  labelPrefix="Joined"
                  collectionTime={user.created_time}
                  compact
                />
              </EntityLink>
              <CardBottomRightChipStack>
                <SlimChip
                  label={userRoleName(user.role)}
                  size="small"
                  color={user.role === UserRole.ADMIN ? "secondary" : "default"}
                />
                {user.ref_id === topLevelInfo.user.ref_id && (
                  <SlimChip label="you" size="small" color="primary" />
                )}
              </CardBottomRightChipStack>
            </EntityCard>
          ))}
        </EntityStack>

        <Typography
          id="admin-invites-title"
          variant="subtitle2"
          sx={{ marginTop: "1rem" }}
        >
          Invites
        </Typography>

        {invites.length === 0 ? (
          <Typography id="admin-invites-empty" variant="body2">
            No invites yet. Sign-up here is by invite only, so invite the people
            you want on this instance.
          </Typography>
        ) : (
          <EntityStack>
            {invites.map((invite) => (
              <EntityCard
                key={invite.ref_id}
                entityId={`admin-invite-${invite.ref_id}`}
              >
                <EntityLink
                  to={`/app/workspace/admin/users/invites/${invite.ref_id}`}
                >
                  {invite.email_address}
                  <TimeDiffTag
                    today={topLevelInfo.today}
                    labelPrefix="Invited"
                    collectionTime={invite.created_time}
                    compact
                  />
                </EntityLink>
                <CardBottomRightChipStack>
                  <SlimChip
                    label={inviteStatusName(invite.status)}
                    size="small"
                    color={
                      invite.status === InviteStatus.PENDING
                        ? "primary"
                        : "default"
                    }
                  />
                </CardBottomRightChipStack>
              </EntityCard>
            ))}
          </EntityStack>
        )}
      </NestingAwareBlock>

      <NestedOutlet />
    </EntityPanel>
  );
}

export const ErrorBoundary = makeBranchErrorBoundary(
  "/app/workspace/admin",
  z.object({}),
  {
    error: () => `There was an error loading the users! Please try again!`,
  },
);
