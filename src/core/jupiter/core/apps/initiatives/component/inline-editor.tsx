import type {
  AspectSummary,
  ChapterSummary,
  Contact,
  GoalSummary,
  Initiative,
  LifePlan,
  Location,
  MilestoneSummary,
  Tag,
  UserLight,
} from "@jupiter/webapi-client";
import { NamedEntityTag, WorkspaceFeature } from "@jupiter/webapi-client";
import {
  FormControl,
  OutlinedInput,
  Stack,
} from "@mui/material";
import { useRef } from "react";

import { LifePlanAssociations } from "#/core/apps/life_plan/components/life-plan-associations";
import { lifePlanBirthdayDate } from "#/core/apps/life_plan/root";
import { InitiativeDateInput } from "#/core/apps/initiatives/component/date-input";
import type { InitiativeLifePlanValue } from "#/core/apps/initiatives/inline-rows";
import {
  initiativeDatesProblem,
  initiativeNameProblem,
  initiativeRowFields,
  initiativeRowValues,
} from "#/core/apps/initiatives/inline-rows";
import { aDateToDate } from "#/core/common/adate";
import { IsKeySelect } from "#/core/common/component/is-key-select";
import { entityLinkStd } from "#/core/common/entity-link";
import { ContactsEditor } from "#/core/common/sub/contacts/component/contacts-editor";
import { LocationsEditor } from "#/core/common/sub/locations/component/locations-editor";
import { TagsEditor } from "#/core/common/sub/tags/component/tags-editor";
import { InlineRowField } from "#/core/infra/component/inline-row";
import { StrataSection } from "#/core/infra/component/strata-section";
import { useBigScreen } from "#/core/infra/component/use-big-screen";
import { useInlineRow } from "#/core/infra/component/use-inline-row";
import type { TopLevelInfo } from "#/core/infra/top-level-context";
import { isWorkspaceFeatureAvailable } from "#/core/workspaces/root";

interface InitiativeInlineEditorProps {
  /** The initiative's own page, whose action takes the rows. */
  action: string;
  topLevelInfo: TopLevelInfo;
  lifePlan: LifePlan | null;
  allAspects: AspectSummary[];
  allChapters: ChapterSummary[];
  allGoals: GoalSummary[];
  allMilestones: MilestoneSummary[];
  allTags: Array<Tag>;
  tags: Array<Tag>;
  allContacts: Array<Contact>;
  contacts: Array<Contact>;
  location: Location | null;
  inputsEnabled: boolean;
  entityOwner: UserLight;
  initiative: Initiative;
}

/**
 * An initiative's properties other than its status, edited in place (ADR 0029). Each row saves on its own
 * when it changes, and says whether it is saved; there is no Save.
 */
export function InitiativeInlineEditor(props: InitiativeInlineEditorProps) {
  const { action, inputsEnabled: enabled } = props;
  const isBigScreen = useBigScreen();
  const saved = initiativeRowValues(props.initiative);
  const fields = initiativeRowFields;

  const name = useInlineRow({
    action,
    row: "name",
    saved: saved.name,
    toFields: fields.name,
    validate: initiativeNameProblem,
  });
  const key = useInlineRow({
    action,
    row: "key",
    saved: saved.key,
    toFields: fields.key,
  });
  const dates = useInlineRow({
    action,
    row: "dates",
    saved: saved.dates,
    toFields: fields.dates,
    validate: initiativeDatesProblem,
  });
  const lifePlan = useInlineRow({
    action,
    row: "life-plan",
    saved: saved.lifePlan,
    toFields: fields.lifePlan,
  });

  // The life plan picker reports an aspect change as three changes at once (the
  // aspect, then the chapter and goal it clears): they are put together here, so
  // the row saves them as one.
  const lifePlanValue = useRef<InitiativeLifePlanValue>(lifePlan.value);
  lifePlanValue.current = lifePlan.value;
  const changeLifePlan = (patch: Partial<InitiativeLifePlanValue>) => {
    lifePlanValue.current = { ...lifePlanValue.current, ...patch };
    lifePlan.commit(lifePlanValue.current);
  };

  const owner = entityLinkStd(
    NamedEntityTag.INITIATIVE,
    props.initiative.ref_id,
  );
  const direction = isBigScreen ? "row" : "column";

  return (
    <StrataSection id="initiative-properties" title="Properties" bare>
      <Stack spacing={1.5} useFlexGap>
        <InlineRowField id="name" label="Name" row={name}>
          <Stack direction="row" spacing={1} useFlexGap>
            <OutlinedInput
              id="initiative-name-input"
              name="name"
              inputProps={{ "aria-label": "Name" }}
              fullWidth
              disabled={!enabled}
              value={name.value}
              onChange={(e) => name.edit(e.target.value)}
              onBlur={() => name.commit()}
              onKeyDown={(e) => {
                if (e.key === "Enter") {
                  e.preventDefault();
                  name.commit();
                }
              }}
            />
            <InlineRowField id="key" label="Key" row={key} compact>
              <IsKeySelect
                name="isKey"
                value={key.value}
                inputsEnabled={enabled}
                onChange={(value) => key.commit(value)}
              />
            </InlineRowField>
          </Stack>
        </InlineRowField>

        <InlineRowField id="dates" label="Dates" row={dates}>
          <Stack direction="row" spacing={1} useFlexGap>
            <InitiativeDateInput
              name="startDate"
              label="Starts"
              edge="start"
              value={dates.value.start}
              inputsEnabled={enabled}
              onChange={(start) => dates.commit({ ...dates.value, start })}
            />
            <InitiativeDateInput
              name="endDate"
              label="Ends"
              edge="end"
              value={dates.value.end}
              inputsEnabled={enabled}
              onChange={(end) => dates.commit({ ...dates.value, end })}
            />
          </Stack>
        </InlineRowField>

        {props.lifePlan !== null &&
          isWorkspaceFeatureAvailable(
            props.topLevelInfo.workspace,
            WorkspaceFeature.LIFE_PLAN,
          ) && (
            <InlineRowField id="life-plan" label="Life plan" row={lifePlan}>
              <LifePlanAssociations
                inputsEnabled={enabled}
                allAspects={props.allAspects}
                aspectValue={lifePlan.value.aspect}
                onAspectChange={(aspect) => changeLifePlan({ aspect })}
                allChapters={props.allChapters}
                chapterValue={lifePlan.value.chapter}
                onChapterChange={(chapter) => changeLifePlan({ chapter })}
                allGoals={props.allGoals}
                goalValue={lifePlan.value.goal}
                onGoalChange={(goal) => changeLifePlan({ goal })}
                birthday={lifePlanBirthdayDate(props.lifePlan)}
                today={aDateToDate(props.topLevelInfo.today)}
                allMilestones={props.allMilestones}
              />
            </InlineRowField>
          )}

        <Stack direction={direction} useFlexGap spacing={1}>
          <FormControl fullWidth sx={{ minWidth: 0 }}>
            <TagsEditor
              name="tags"
              aloneOnLine
              allTags={props.allTags}
              linkedTags={props.tags}
              defaultValue={props.tags.map((tag) => tag.ref_id)}
              inputsEnabled={enabled}
              entityOwnerRefId={props.entityOwner.ref_id}
              owner={owner}
            />
          </FormControl>
          <FormControl fullWidth sx={{ minWidth: 0 }}>
            <ContactsEditor
              name="contacts_names"
              aloneOnLine
              allContacts={props.allContacts}
              linkedContacts={props.contacts}
              defaultValue={props.contacts.map((contact) => contact.ref_id)}
              inputsEnabled={enabled}
              entityOwnerRefId={props.entityOwner.ref_id}
              owner={owner}
            />
          </FormControl>
          <FormControl fullWidth sx={{ minWidth: 0 }}>
            <LocationsEditor
              name="locations"
              aloneOnLine
              linkedLocation={props.location}
              inputsEnabled={enabled}
              entityOwnerRefId={props.entityOwner.ref_id}
              owner={owner}
            />
          </FormControl>
        </Stack>
      </Stack>
    </StrataSection>
  );
}
