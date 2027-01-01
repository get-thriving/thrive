import type {
  BigPlan,
  EntityId,
  Habit,
  Initiative,
} from "@jupiter/webapi-client";
import {
  InitiativeHomeWidgetProperties,
  KeyBigPlansProgressHomeWidgetProperties,
  KeyHabitsStreaksHomeWidgetProperties,
  NamedEntityTag,
  WidgetDimension,
  WidgetType,
  WorkspaceFeature,
} from "@jupiter/webapi-client";
import { FormControl, InputLabel, Stack, Typography } from "@mui/material";
import type {
  ActionFunctionArgs,
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import {
  redirect,
  useActionData,
  useNavigation,
  useParams,
  useSearchParams,
} from "react-router";
import { useContext, useEffect } from "react";
import { z } from "zod";
import { parseForm, parseParams, parseQuery } from "zodix";
import { makeLeafErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { GlobalError } from "@jupiter/core/infra/component/errors";
import { noErrorNoData } from "@jupiter/core/infra/action-result";
import { InlineRowField } from "@jupiter/core/infra/component/inline-row";
import { useInlineRow } from "@jupiter/core/infra/component/use-inline-row";
import { EntityPanel } from "@jupiter/core/infra/component/layout/entity-panel";
import { DisplayType } from "@jupiter/core/infra/component/use-nested-entities";
import { TopLevelInfoContext } from "@jupiter/core/infra/top-level-context";
import { SectionCard } from "@jupiter/core/infra/component/section-card";
import { WidgetTypeSelector } from "@jupiter/core/home/component/widget-type-selector";
import { WidgetDimensionSelector } from "@jupiter/core/home/component/widget-dimension-selector";
import {
  WidgetPropertiesEditor,
  widgetPropertiesFields,
  widgetPropertiesRefIds,
} from "@jupiter/core/home/component/widget-properties-editor";
import { RowAndColSelector } from "@jupiter/core/home/component/row-and-col-selector";
import {
  widgetPropertiesFromForm,
  widgetTypeHasProperties,
} from "@jupiter/core/home/sub/widget/root";
import { isWorkspaceFeatureAvailable } from "@jupiter/core/workspaces/root";
import {
  handleActionApiError,
  handleLoaderApiError,
} from "@jupiter/core/infra/errors.server";
import { useLoaderDataSafeForAnimation } from "@jupiter/core/infra/component/use-loader-data-for-animation";
import { standardShouldRevalidate } from "@jupiter/core/infra/should-revalidate";
import { getLoggedInApiClient } from "@jupiter/core/infra/api-clients.server";
import { strataEntityLabel } from "@jupiter/core/infra/strata/strata-entity-label";

const ParamsSchema = z.object({
  id: z.string(),
  widgetId: z.string(),
});

const QuerySchema = z.object({
  row: z.coerce.number().optional(),
  col: z.coerce.number().optional(),
});

// The rows of the inline editor (ADR 0029): where the widget is and how big,
// which the WebAPI moves and resizes in one go, and what it lists.
const RowFormSchema = z.discriminatedUnion("row", [
  z.object({
    row: z.literal("geometry"),
    widgetRow: z.coerce.number(),
    widgetCol: z.coerce.number(),
    widgetDimension: z.nativeEnum(WidgetDimension),
  }),
  z.object({
    row: z.literal("properties"),
    propertiesKind: z.union([
      z.literal(KeyHabitsStreaksHomeWidgetProperties.kind.KEY_HABITS_STREAKS),
      z.literal(
        KeyBigPlansProgressHomeWidgetProperties.kind.KEY_BIG_PLANS_PROGRESS,
      ),
      z.literal(InitiativeHomeWidgetProperties.kind.INITIATIVE),
    ]),
    // Each kind sends its own field, so only one of these is ever there.
    habitRefIds: z.string().optional(),
    bigPlanRefIds: z.string().optional(),
    initiativeRefId: z.string().optional(),
  }),
]);

const UpdateFormSchema = z.discriminatedUnion("intent", [
  z.object({
    intent: z.literal("archive"),
  }),
  z.object({
    intent: z.literal("remove"),
  }),
]);

interface GeometryValue {
  row: number;
  col: number;
  dimension: WidgetDimension;
}

export const handle = {
  displayType: DisplayType.LEAF,
  label: strataEntityLabel("Widget"),
};

export async function loader({ request, params }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id, widgetId } = parseParams(params, ParamsSchema);

  try {
    const [homeConfig, tab, widget] = await Promise.all([
      apiClient.home.homeConfigLoad({}),
      apiClient.home.homeTabLoad({
        ref_id: id,
        allow_archived: false,
      }),
      apiClient.home.homeWidgetLoad({
        ref_id: widgetId,
        allow_archived: true,
      }),
    ]);

    // Only the widgets that have properties to configure need the habits, big
    // plans or initiatives to pick from, and those can only be listed when the workspace has
    // the feature turned on.
    let allHabits: Habit[] = [];
    let allBigPlans: BigPlan[] = [];
    let allInitiatives: Initiative[] = [];
    let propertiesUnavailableMessage: string | null = null;
    if (widgetTypeHasProperties(widget.widget.the_type)) {
      const summaries = await apiClient.application.getSummaries({
        include_workspace: true,
      });
      const workspace = summaries.workspace!;
      switch (widget.widget.the_type) {
        case WidgetType.KEY_HABITS_STREAKS: {
          if (
            !isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.HABITS)
          ) {
            propertiesUnavailableMessage =
              "The habits feature is not enabled in this workspace, so the habits this widget shows cannot be changed.";
            break;
          }
          const habitsResponse = await apiClient.habits.habitFind({
            allow_archived: false,
            include_tags: false,
            include_notes: false,
            include_life_plan: false,
            include_inbox_tasks: false,
          });
          allHabits = habitsResponse.entries.map(
            (entry) => entry.habit,
          ) as Habit[];
          break;
        }
        case WidgetType.KEY_BIG_PLANS_PROGRESS: {
          if (
            !isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.BIG_PLANS)
          ) {
            propertiesUnavailableMessage =
              "The big plans feature is not enabled in this workspace, so the big plans this widget shows cannot be changed.";
            break;
          }
          const bigPlansResponse = await apiClient.bigPlans.bigPlanFind({
            allow_archived: false,
          });
          allBigPlans = bigPlansResponse.entries.map(
            (entry) => entry.big_plan,
          ) as BigPlan[];
          break;
        }
        case WidgetType.INITIATIVE: {
          if (
            !isWorkspaceFeatureAvailable(
              workspace,
              WorkspaceFeature.INITIATIVES,
            )
          ) {
            propertiesUnavailableMessage =
              "The initiatives feature is not enabled in this workspace, so the initiative this widget shows cannot be changed.";
            break;
          }
          const initiativesResponse =
            await apiClient.initiatives.initiativeFind({
              allow_archived: false,
            });
          allInitiatives = initiativesResponse.entries.map(
            (entry) => entry.initiative,
          );
          break;
        }
      }
    }

    return {
      widget: widget.widget,
      widgetConstraints: homeConfig.widget_constraints,
      tab: tab.tab,
      widgets: tab.widgets,
      allHabits,
      allBigPlans,
      allInitiatives,
      propertiesUnavailableMessage,
    };
  } catch (error) {
    handleLoaderApiError(error);
  }
}

export async function action({ request, params }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id, widgetId } = parseParams(params, ParamsSchema);
  const intent = (await request.clone().formData()).get("intent");

  // A row stays on the page, which loads again, as the tab shows the widget.
  if (intent === "row") {
    try {
      const row = await parseForm(request, RowFormSchema);
      if (row.row === "geometry") {
        await apiClient.home.homeWidgetMoveAndResize({
          ref_id: widgetId,
          row: row.widgetRow,
          col: row.widgetCol,
          dimension: row.widgetDimension,
        });
      } else {
        await apiClient.home.homeWidgetUpdateProperties({
          ref_id: widgetId,
          properties: widgetPropertiesFromForm(row),
        });
      }
      return noErrorNoData();
    } catch (error) {
      return handleActionApiError(error);
    }
  }

  const form = await parseForm(request, UpdateFormSchema);

  try {
    switch (form.intent) {
      case "archive":
        await apiClient.home.homeWidgetArchive({
          ref_id: widgetId,
        });
        return redirect(`/app/workspace/home/settings/tabs/${id}`);

      case "remove":
        await apiClient.home.homeWidgetRemove({
          ref_id: widgetId,
        });
        return redirect(`/app/workspace/home/settings/tabs/${id}`);
    }
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export default function Widget() {
  const { id } = useParams();
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const actionData = useActionData<typeof action>();
  const navigation = useNavigation();
  const topLevelInfo = useContext(TopLevelInfoContext);
  const inputsEnabled = navigation.state === "idle";

  const [searchParams] = useSearchParams();
  const query = parseQuery(searchParams, QuerySchema);

  const widgetAction = `/app/workspace/home/settings/tabs/${id}/widgets/${loaderData.widget.ref_id}`;
  const properties = useInlineRow({
    action: widgetAction,
    row: "properties",
    saved: widgetPropertiesRefIds(
      loaderData.widget.the_type,
      loaderData.widget.properties,
    ),
    toFields: (refIds: Array<EntityId>) =>
      widgetPropertiesFields(loaderData.widget.the_type, refIds),
  });
  const geometry = useInlineRow({
    action: widgetAction,
    row: "geometry",
    saved: {
      row: loaderData.widget.geometry.row,
      col: loaderData.widget.geometry.col,
      dimension: loaderData.widget.geometry.dimension,
    } as GeometryValue,
    toFields: (value: GeometryValue) => ({
      widgetRow: String(value.row),
      widgetCol: String(value.col),
      widgetDimension: value.dimension,
    }),
  });

  // A place picked on the tab, with its Move, is a move made.
  const { commit: commitGeometry } = geometry;
  useEffect(() => {
    if (query.row === undefined || query.col === undefined) {
      return;
    }
    commitGeometry({
      ...geometry.value,
      row: query.row,
      col: query.col,
    });
    // Only a new place picked moves it, not each change of the row.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [query.row, query.col]);

  return (
    <EntityPanel
      kind="leaf"
      key={`home-tab-widgets-${loaderData.widget.ref_id}`}
      entityType={NamedEntityTag.HOME_WIDGET}
      entityRefId={loaderData.widget.ref_id}
      fakeKey={`home/settings/tabs/${id}/widgets/${loaderData.widget.ref_id}`}
      returnLocation={`/app/workspace/home/settings/tabs/${id}`}
      inputsEnabled={inputsEnabled}
      showArchiveAndRemoveButton
    >
      <GlobalError actionResult={actionData} />
      <SectionCard title="Widget Settings">
        <FormControl fullWidth disabled>
          <InputLabel id="type">Type</InputLabel>
          <WidgetTypeSelector
            labelId="type"
            user={topLevelInfo.user}
            workspace={topLevelInfo.workspace}
            name="type"
            inputsEnabled={false}
            defaultValue={loaderData.widget.the_type}
            target={loaderData.tab.target}
            widgetConstraints={loaderData.widgetConstraints}
          />
        </FormControl>

        <InlineRowField id="geometry" label="Placement" row={geometry}>
          <Stack spacing={2} useFlexGap>
            <FormControl fullWidth disabled>
              <RowAndColSelector
                namePrefix="widget"
                target={loaderData.tab.target}
                homeTab={loaderData.tab}
                widgets={loaderData.widgets}
                row={geometry.value.row}
                col={geometry.value.col}
                onRowAndColChange={(row, col) =>
                  geometry.commit({ ...geometry.value, row, col })
                }
                inputsEnabled={inputsEnabled}
              />
            </FormControl>

            <FormControl fullWidth disabled>
              <InputLabel id="dimension">Dimension</InputLabel>
              <WidgetDimensionSelector
                labelId="dimension"
                name="widgetDimension"
                inputsEnabled={inputsEnabled}
                value={geometry.value.dimension}
                onChange={(dimension) =>
                  geometry.commit({ ...geometry.value, dimension })
                }
                target={loaderData.tab.target}
                widgetType={loaderData.widget.the_type}
                widgetConstraints={loaderData.widgetConstraints}
              />
            </FormControl>
          </Stack>
        </InlineRowField>
      </SectionCard>

      {widgetTypeHasProperties(loaderData.widget.the_type) && (
        <SectionCard title="Widget Properties">
          {loaderData.propertiesUnavailableMessage === null ? (
            <InlineRowField
              id="properties"
              label="What it shows"
              row={properties}
            >
              <WidgetPropertiesEditor
                widgetType={loaderData.widget.the_type}
                properties={loaderData.widget.properties}
                allHabits={loaderData.allHabits}
                allBigPlans={loaderData.allBigPlans}
                allInitiatives={loaderData.allInitiatives}
                inputsEnabled={inputsEnabled}
                onChange={(refIds) => properties.commit(refIds)}
              />
            </InlineRowField>
          ) : (
            <Typography color="text.secondary">
              {loaderData.propertiesUnavailableMessage}
            </Typography>
          )}
        </SectionCard>
      )}
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  "/app/workspace/home/settings",
  ParamsSchema,
  {
    notFound: () => `Could not find the widget!`,
    error: () => `There was an error managing the widget! Please try again!`,
  },
);
