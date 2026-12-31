import {
  EntityId,
  HomeConfig,
  HomeTab,
  HomeTabTarget,
  DocsHelpSubject,
} from "@jupiter/webapi-client";
import { z } from "zod";
import {
  ActionFunctionArgs,
  LoaderFunctionArgs,
  redirect,
  Form,
  ShouldRevalidateFunction,
  useActionData,
} from "react-router";
import { parseForm } from "zodix";
import { IconButton, Stack } from "@mui/material";
import ArrowUpwardIcon from "@mui/icons-material/ArrowUpward";
import ArrowDownwardIcon from "@mui/icons-material/ArrowDownward";
import {
  shiftTabDownInListOfTabs,
  shiftTabUpInListOfTabs,
  sortTabsByOrder,
} from "@jupiter/core/home/sub/tab/root";
import { DisplayType } from "@jupiter/core/infra/component/use-nested-entities";
import { GlobalError } from "@jupiter/core/infra/component/errors";
import { makeBranchErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { EntityNoNothingCard } from "@jupiter/core/infra/component/entity-no-nothing-card";
import { StandardDivider } from "@jupiter/core/infra/component/standard-divider";
import {
  EntityCard,
  EntityLink,
} from "@jupiter/core/infra/component/entity-card";
import { NestingAwareBlock } from "@jupiter/core/infra/component/layout/nesting-aware-block";
import { NestedOutlet } from "@jupiter/core/infra/component/layout/nested-outlet";
import { useOpenDefaultBranch } from "@jupiter/core/infra/component/layout/use-open-default-branch";
import { EntityPanel } from "@jupiter/core/infra/component/layout/entity-panel";
import { PanelNewAction } from "@jupiter/core/infra/component/layout/panel-new-action";
import { EntityNameComponent } from "@jupiter/core/common/component/entity-name";
import EntityIconComponent from "@jupiter/core/infra/component/entity-icon";
import { handleActionApiError } from "@jupiter/core/infra/errors.server";
import { useLoaderDataSafeForAnimation } from "@jupiter/core/infra/component/use-loader-data-for-animation";
import { standardShouldRevalidate } from "@jupiter/core/infra/should-revalidate";
import { getLoggedInApiClient } from "@jupiter/core/infra/api-clients.server";
import { openDefaultBranch } from "@jupiter/core/infra/open-default-branch.server";
import { getIntent, makeIntent } from "@jupiter/core/infra/intent";

const ParamsSchema = z.object({});

const UpdateFormSchema = z.object({
  intent: z.string(),
});

export const handle = {
  displayType: DisplayType.TRUNK,
  label: "Home settings",
};

export async function loader({ request }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);

  const homeConfigResponse = await apiClient.home.homeConfigLoad({});

  await openDefaultBranch(request, apiClient, TRUNK_PATH, () =>
    firstTabPath(homeConfigResponse.home_config, homeConfigResponse.tabs),
  );

  return {
    homeConfig: homeConfigResponse.home_config,
    tabs: homeConfigResponse.tabs,
  };
}

export async function action({ request }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const form = await parseForm(request, UpdateFormSchema);

  const { intent, args } = getIntent<{
    refId: string;
    newOrderOfTabs: EntityId[];
  }>(form.intent);

  try {
    switch (intent) {
      case "reorder-big-screen-tab": {
        if (!args?.refId || !args?.newOrderOfTabs) {
          throw new Response("Missing required arguments", { status: 400 });
        }

        await apiClient.home.reorderTabs({
          target: HomeTabTarget.BIG_SCREEN,
          order_of_tabs: args.newOrderOfTabs,
        });

        return redirect("/app/workspace/home/settings");
      }
      case "reorder-small-screen-tab": {
        if (!args?.refId || !args?.newOrderOfTabs) {
          throw new Response("Missing required arguments", { status: 400 });
        }

        await apiClient.home.reorderTabs({
          target: HomeTabTarget.SMALL_SCREEN,
          order_of_tabs: args.newOrderOfTabs,
        });

        return redirect("/app/workspace/home/settings");
      }

      default:
        throw new Response("Bad Intent", { status: 400 });
    }
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

const TRUNK_PATH = "/app/workspace/home/settings";

/** Where the first tab of the list is, those for a big screen going first. */
function firstTabPath(
  homeConfig: HomeConfig,
  tabs: Array<HomeTab>,
): string | undefined {
  const [first] = [
    HomeTabTarget.BIG_SCREEN,
    HomeTabTarget.SMALL_SCREEN,
  ].flatMap((target) =>
    sortTabsByOrder(
      tabs.filter((tab) => tab.target === target),
      homeConfig.order_of_tabs[target],
    ),
  );
  return first === undefined ? undefined : `${TRUNK_PATH}/tabs/${first.ref_id}`;
}

export default function HomeSettings() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const actionData = useActionData<typeof action>();

  const bigScreenTabs = sortTabsByOrder(
    loaderData.tabs.filter((tab) => tab.target === HomeTabTarget.BIG_SCREEN),
    loaderData.homeConfig.order_of_tabs[HomeTabTarget.BIG_SCREEN],
  );
  const smallScreenTabs = sortTabsByOrder(
    loaderData.tabs.filter((tab) => tab.target === HomeTabTarget.SMALL_SCREEN),
    loaderData.homeConfig.order_of_tabs[HomeTabTarget.SMALL_SCREEN],
  );

  useOpenDefaultBranch(firstTabPath(loaderData.homeConfig, loaderData.tabs));

  return (
    <EntityPanel
      kind="trunk"
      key={"home/settings"}
      returnLocation="/app/workspace"
      actions={
        <PanelNewAction
          kind="trunk"
          link="/app/workspace/home/settings/tabs/new"
        />
      }
    >
      <NestingAwareBlock>
        <GlobalError actionResult={actionData} />
        <Form method="post">
          <Stack spacing={2} useFlexGap>
            {loaderData.tabs.length === 0 && (
              <EntityNoNothingCard
                title="You Have To Start Somewhere"
                message="There are no tabs to show. You can create a new tab."
                newEntityLocations="/app/workspace/home/settings/tabs/new"
                helpSubject={DocsHelpSubject.HOME}
              />
            )}

            <TabList
              title="Big Screen Tabs"
              tabs={bigScreenTabs}
              target={HomeTabTarget.BIG_SCREEN}
              reorderIntent="reorder-big-screen-tab"
              homeConfigRefId={loaderData.homeConfig.ref_id}
              orderOfTabs={
                loaderData.homeConfig.order_of_tabs[HomeTabTarget.BIG_SCREEN]
              }
            />

            <TabList
              title="Small Screen Tabs"
              tabs={smallScreenTabs}
              target={HomeTabTarget.SMALL_SCREEN}
              reorderIntent="reorder-small-screen-tab"
              homeConfigRefId={loaderData.homeConfig.ref_id}
              orderOfTabs={
                loaderData.homeConfig.order_of_tabs[HomeTabTarget.SMALL_SCREEN]
              }
            />
          </Stack>
        </Form>
      </NestingAwareBlock>

      <NestedOutlet />
    </EntityPanel>
  );
}

export const ErrorBoundary = makeBranchErrorBoundary(
  "/app/workspace",
  ParamsSchema,
  {
    notFound: () => `Could not find the home settings!`,
    error: () =>
      `There was an error loading the home settings! Please try again!`,
  },
);

interface TabListProps {
  title: string;
  tabs: HomeTab[];
  target: HomeTabTarget;
  reorderIntent: string;
  homeConfigRefId: string;
  orderOfTabs: EntityId[];
}

function TabList(props: TabListProps) {
  if (props.tabs.length === 0) {
    return null;
  }

  return (
    <Stack spacing={1} useFlexGap>
      <StandardDivider title={props.title} size="small" />
      {props.tabs.map((tab) => (
        <EntityCard
          entityId={`home-tab-${tab.ref_id}`}
          key={`home-tab-${tab.ref_id}`}
          indent={0}
          extraControls={
            <>
              <IconButton
                size="medium"
                type="submit"
                name="intent"
                aria-label={`Move ${tab.name} up`}
                value={makeIntent(props.reorderIntent, {
                  refId: props.homeConfigRefId,
                  newOrderOfTabs: shiftTabUpInListOfTabs(
                    tab,
                    props.orderOfTabs,
                  ),
                })}
              >
                <ArrowUpwardIcon fontSize="medium" />
              </IconButton>

              <IconButton
                size="medium"
                type="submit"
                name="intent"
                aria-label={`Move ${tab.name} down`}
                value={makeIntent(props.reorderIntent, {
                  refId: props.homeConfigRefId,
                  newOrderOfTabs: shiftTabDownInListOfTabs(
                    tab,
                    props.orderOfTabs,
                  ),
                })}
              >
                <ArrowDownwardIcon fontSize="medium" />
              </IconButton>
            </>
          }
        >
          <EntityLink to={`/app/workspace/home/settings/tabs/${tab.ref_id}`}>
            {tab.icon && <EntityIconComponent icon={tab.icon} />}
            <EntityNameComponent name={tab.name} />
          </EntityLink>
        </EntityCard>
      ))}
    </Stack>
  );
}
