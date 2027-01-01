import { Stack, Typography } from "@mui/material";
import { DateTime } from "luxon";
import type {
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { z } from "zod";
import { parseQuery } from "zodix";

import { InitiativePicker } from "#/core/apps/initiatives/component/picker";
import { InitiativeSubjectIcon } from "#/core/apps/initiatives/sub/measure/component/subject-icon";
import { loadSubjectFacts } from "#/core/apps/initiatives/sub/measure/load-subject-facts.server";
import type { InitiativeSubjectLink } from "#/core/apps/initiatives/sub/measure/subject";
import {
  initiativeSubjectLocation,
  parseInitiativeSubject,
} from "#/core/apps/initiatives/sub/measure/subject";
import { entityLinkStd } from "#/core/common/entity-link";
import { getLoggedInApiClient } from "#/core/infra/api-clients.server";
import { makeLeafErrorBoundary } from "#/core/infra/component/error-boundary";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import { SectionCard } from "#/core/infra/component/section-card";
import { useLoaderDataSafeForAnimation } from "#/core/infra/component/use-loader-data-for-animation";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import { handleLoaderApiError } from "#/core/infra/errors.server";
import { basicShouldRevalidate } from "#/core/infra/should-revalidate";

const ParamsSchema = z.object({});

/** What to add, as an entity link: `Habit:std:22`. */
const QuerySchema = z.object({
  subject: z
    .string()
    .transform(parseInitiativeSubject)
    .refine((it): it is InitiativeSubjectLink => it !== null),
});

export const handle = {
  displayType: DisplayType.LEAF,
  label: "Add to initiative",
};

export async function loader({ request }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { subject } = parseQuery(request, QuerySchema);

  try {
    const [facts, initiatives, alreadyIn] = await Promise.all([
      loadSubjectFacts(apiClient, subject, DateTime.now().toISODate()),
      apiClient.initiatives.initiativeFind({
        allow_archived: false,
        include_measures: false,
        include_tags: false,
        include_life_plan: false,
        include_notes: false,
      }),
      apiClient.initiatives.initiativeMeasureFindForSubject({
        subject: entityLinkStd(subject.tag, subject.refId),
      }),
    ]);
    return {
      subject,
      name: facts.name,
      entries: initiatives.entries,
      measures: alreadyIn.entries.map((entry) => entry.measure.measure),
    };
  } catch (error) {
    handleLoaderApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction = basicShouldRevalidate;

export default function AddToInitiative() {
  const { subject, name, entries, measures } =
    useLoaderDataSafeForAnimation<typeof loader>();
  return (
    <EntityPanel
      kind="leaf"
      key="initiatives/add"
      fakeKey="initiatives/add"
      returnLocation={initiativeSubjectLocation(subject)}
      inputsEnabled={true}
    >
      <SectionCard id="initiative-picker" title="Add To Initiative">
        <Stack direction="row" spacing={1} sx={{ alignItems: "center" }}>
          <InitiativeSubjectIcon tag={subject.tag} color="action" />
          <Typography sx={{ fontWeight: 600 }}>{name}</Typography>
        </Stack>
        <InitiativePicker
          subject={subject}
          entries={entries}
          measures={measures}
        />
      </SectionCard>
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  "/app/workspace/apps/initiatives",
  ParamsSchema,
  {
    notFound: () => `Could not find what to add to an initiative!`,
    error: () =>
      `There was an error finding the initiatives to add to! Please try again!`,
  },
);
