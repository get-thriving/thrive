// The tabs of a user's home and the widgets on them, as the WebUI gets them
// (ADR 0027).
import type {
  EntityId,
  EntityName,
  HomeTab,
  HomeWidget,
  Timestamp,
  WidgetDimension,
  WidgetType,
  WidgetTypeConstraints,
} from "@jupiter/webapi-client";
import {
  BigScreenHomeTabWidgetPlacement,
  EmptyHomeWidgetProperties,
  HomeTabTarget,
  SmallScreenHomeTabWidgetPlacement,
} from "@jupiter/webapi-client";

function aTab(
  refId: string,
  target: HomeTabTarget,
  widgetPlacement: HomeTab["widget_placement"],
): HomeTab {
  return {
    ref_id: refId as EntityId,
    version: 1,
    archived: false,
    created_time: "2026-06-01T09:00:00Z" as Timestamp,
    last_modified_time: "2026-06-01T09:00:00Z" as Timestamp,
    name: `Tab ${refId}` as EntityName,
    home_config_ref_id: "1",
    target,
    widget_placement: widgetPlacement,
  };
}

/**
 * A big screen tab whose widgets sit as `columns` say: a list per column, top
 * to bottom, of the ref id of the widget in each cell or null.
 */
export function aBigScreenTab(
  refId: string,
  columns: Array<Array<string | null>>,
): HomeTab {
  return aTab(refId, HomeTabTarget.BIG_SCREEN, {
    kind: BigScreenHomeTabWidgetPlacement.kind.BIG_SCREEN,
    matrix: columns as Array<Array<EntityId | null>>,
    sections: [],
  });
}

/** A phone tab whose widgets sit as `rows` say, top to bottom. */
export function aSmallScreenTab(
  refId: string,
  rows: Array<string | null>,
): HomeTab {
  return aTab(refId, HomeTabTarget.SMALL_SCREEN, {
    kind: SmallScreenHomeTabWidgetPlacement.kind.SMALL_SCREEN,
    matrix: rows as Array<EntityId | null>,
    sections: [],
  });
}

/** A widget of a type and size, with its top left corner at `row`, `col`. */
export function aWidget(
  refId: string,
  type: WidgetType,
  dimension: WidgetDimension,
  row = 0,
  col = 0,
): HomeWidget {
  return {
    ref_id: refId as EntityId,
    version: 1,
    archived: false,
    created_time: "2026-06-01T09:00:00Z" as Timestamp,
    last_modified_time: "2026-06-01T09:00:00Z" as Timestamp,
    name: `Widget ${refId}` as EntityName,
    home_tab_ref_id: "1",
    the_type: type,
    geometry: { row, col, dimension },
    properties: { kind: EmptyHomeWidgetProperties.kind.EMPTY },
  };
}

/** What sizes each widget type comes in, for the big screen and the phone. */
export function widgetConstraintsOf(
  sizes: Partial<
    Record<WidgetType, { big: WidgetDimension[]; small: WidgetDimension[] }>
  >,
): Record<string, WidgetTypeConstraints> {
  return Object.fromEntries(
    Object.entries(sizes).map(([type, { big, small }]) => [
      type,
      {
        allowed_dimensions: {
          [HomeTabTarget.BIG_SCREEN]: big,
          [HomeTabTarget.SMALL_SCREEN]: small,
        },
      },
    ]),
  );
}
