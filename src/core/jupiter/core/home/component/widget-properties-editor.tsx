import {
  InitiativeHomeWidgetProperties,
  KeyBigPlansProgressHomeWidgetProperties,
  KeyHabitsStreaksHomeWidgetProperties,
  WidgetType,
} from "@jupiter/webapi-client";
import type {
  BigPlan,
  EntityId,
  Habit,
  Initiative,
} from "@jupiter/webapi-client";

import { KeyBigPlansProgressPropertiesEditor } from "#/core/apps/big_plans/component/key-big-plans-progress-properties-editor";
import { KeyHabitsStreaksPropertiesEditor } from "#/core/apps/habits/component/key-habits-streaks-properties-editor";
import { InitiativeWidgetPropertiesEditor } from "#/core/apps/initiatives/component/widget-properties-editor";
import {
  initiativeWidgetInitiativeRefId,
  keyBigPlansProgressBigPlanRefIds,
  keyHabitsStreaksHabitRefIds,
  type HomeWidgetProperties,
} from "#/core/home/sub/widget/root";

interface WidgetPropertiesEditorProps {
  widgetType: WidgetType;
  properties: HomeWidgetProperties;
  /** The habits that can be picked, for the widgets that show habits. */
  allHabits: Habit[];
  /** The big plans that can be picked, for the widgets that show big plans. */
  allBigPlans: BigPlan[];
  /** The initiatives that can be picked, for the widget that shows one. */
  allInitiatives: Initiative[];
  inputsEnabled: boolean;
  /** Called with the whole list each time it changes, to save it. */
  onChange?: (refIds: EntityId[]) => void;
}

/** The ids a widget's properties list, for the widgets that have them. */
export function widgetPropertiesRefIds(
  widgetType: WidgetType,
  properties: HomeWidgetProperties,
): EntityId[] {
  switch (widgetType) {
    case WidgetType.KEY_HABITS_STREAKS:
      return keyHabitsStreaksHabitRefIds(properties);
    case WidgetType.KEY_BIG_PLANS_PROGRESS:
      return keyBigPlansProgressBigPlanRefIds(properties);
    case WidgetType.INITIATIVE: {
      const refId = initiativeWidgetInitiativeRefId(properties);
      return refId === null ? [] : [refId];
    }
    default:
      return [];
  }
}

/** The form fields that save a widget's list, as its page's row takes them. */
export function widgetPropertiesFields(
  widgetType: WidgetType,
  refIds: EntityId[],
): Record<string, string> {
  if (widgetType === WidgetType.KEY_BIG_PLANS_PROGRESS) {
    return {
      propertiesKind:
        KeyBigPlansProgressHomeWidgetProperties.kind.KEY_BIG_PLANS_PROGRESS,
      bigPlanRefIds: refIds.join(","),
    };
  }
  if (widgetType === WidgetType.INITIATIVE) {
    return {
      propertiesKind: InitiativeHomeWidgetProperties.kind.INITIATIVE,
      initiativeRefId: refIds.join(","),
    };
  }
  return {
    propertiesKind:
      KeyHabitsStreaksHomeWidgetProperties.kind.KEY_HABITS_STREAKS,
    habitRefIds: refIds.join(","),
  };
}

/**
 * The form fields for the properties of a widget, which depend on its type.
 *
 * Renders nothing for a type with no properties. See
 * `widgetTypeHasProperties` for which those are.
 */
export function WidgetPropertiesEditor(props: WidgetPropertiesEditorProps) {
  switch (props.widgetType) {
    case WidgetType.KEY_HABITS_STREAKS:
      return (
        <>
          <input
            type="hidden"
            name="propertiesKind"
            value={KeyHabitsStreaksHomeWidgetProperties.kind.KEY_HABITS_STREAKS}
          />
          <KeyHabitsStreaksPropertiesEditor
            name="habitRefIds"
            allHabits={props.allHabits}
            defaultValue={keyHabitsStreaksHabitRefIds(props.properties)}
            inputsEnabled={props.inputsEnabled}
            onChange={props.onChange}
          />
        </>
      );
    case WidgetType.KEY_BIG_PLANS_PROGRESS:
      return (
        <>
          <input
            type="hidden"
            name="propertiesKind"
            value={
              KeyBigPlansProgressHomeWidgetProperties.kind
                .KEY_BIG_PLANS_PROGRESS
            }
          />
          <KeyBigPlansProgressPropertiesEditor
            name="bigPlanRefIds"
            allBigPlans={props.allBigPlans}
            defaultValue={keyBigPlansProgressBigPlanRefIds(props.properties)}
            inputsEnabled={props.inputsEnabled}
            onChange={props.onChange}
          />
        </>
      );
    case WidgetType.INITIATIVE: {
      const { onChange } = props;
      return (
        <>
          <input
            type="hidden"
            name="propertiesKind"
            value={InitiativeHomeWidgetProperties.kind.INITIATIVE}
          />
          <InitiativeWidgetPropertiesEditor
            name="initiativeRefId"
            allInitiatives={props.allInitiatives}
            defaultValue={initiativeWidgetInitiativeRefId(props.properties)}
            inputsEnabled={props.inputsEnabled}
            onChange={(refId) => onChange?.(refId === null ? [] : [refId])}
          />
        </>
      );
    }
    default:
      return null;
  }
}
