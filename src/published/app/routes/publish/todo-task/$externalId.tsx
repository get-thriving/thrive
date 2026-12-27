import { NamedEntityTag } from "@jupiter/webapi-client";
import type { LoaderFunctionArgs, MetaFunction } from "react-router";
import { useContext } from "react";
import { z } from "zod";
import { parseParams } from "zodix";
import { makeLeafErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { EntityPanel } from "@jupiter/core/infra/component/layout/entity-panel";
import { DisplayType } from "@jupiter/core/infra/component/use-nested-entities";
import { TopLevelInfoContext } from "@jupiter/core/infra/top-level-context";
import { TodoTaskInlineEditor } from "@jupiter/core/apps/todo/components/inline-editor";
import { handleLoaderApiError } from "@jupiter/core/infra/errors.server";
import { useLoaderDataSafeForAnimation } from "@jupiter/core/infra/component/use-loader-data-for-animation";
import { getGuestApiClient } from "@jupiter/core/infra/api-clients.server";

import {
  buildPublishedPageMeta,
  metaDescriptorsForPublishedPage,
} from "~/rendering/published-meta";
import { PublishedNote } from "~/rendering/published-note";

const ParamsSchema = z.object({
  externalId: z.string(),
});

export const handle = {
  displayType: DisplayType.LEAF,
};

export async function loader({ request, url, params }: LoaderFunctionArgs) {
  try {
    const { externalId } = parseParams(params, ParamsSchema);
    const apiClient = await getGuestApiClient(request);

    const result = await apiClient.todo.todoTaskLoadPublic({
      external_id: externalId,
    });

    return {
      pageMeta: buildPublishedPageMeta({
        url,
        entityType: NamedEntityTag.TODO_TASK,
        name: result.inbox_task.name,
        note: result.note,
        dateModified: result.inbox_task.last_modified_time,
      }),
      todoTask: result.todo_task,
      inboxTask: result.inbox_task,
      note: result.note ?? null,
      aspect: result.aspect,
      chapter: result.chapter ?? null,
      goal: result.goal ?? null,
      tags: result.tags ?? [],
      contacts: result.contacts ?? [],
      location: result.location ?? null,
    };
  } catch (error) {
    handleLoaderApiError(error);
  }
}

export const meta: MetaFunction<typeof loader> = ({ loaderData }) =>
  metaDescriptorsForPublishedPage(loaderData?.pageMeta);

export default function PublishedTodoTask() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const topLevelInfo = useContext(TopLevelInfoContext);

  return (
    <EntityPanel
      kind="leaf"
      key={`published-todo-task-${loaderData.todoTask.ref_id}`}
      fakeKey={`published-todo-task-${loaderData.todoTask.ref_id}`}
      inputsEnabled={false}
      entityNotEditable={true}
      disabled={true}
    >
      <TodoTaskInlineEditor
        // Read only: nothing posts its rows.
        action=""
        topLevelInfo={topLevelInfo}
        lifePlan={null}
        allAspects={[loaderData.aspect]}
        allChapters={loaderData.chapter ? [loaderData.chapter] : []}
        allGoals={loaderData.goal ? [loaderData.goal] : []}
        allMilestones={[]}
        allTags={loaderData.tags}
        tags={loaderData.tags}
        allContacts={loaderData.contacts}
        contacts={loaderData.contacts}
        location={loaderData.location}
        inputsEnabled={false}
        todoTask={loaderData.todoTask}
        inboxTask={loaderData.inboxTask}
      />

      <PublishedNote note={loaderData.note} />
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary("/", ParamsSchema, {
  notFound: (params) =>
    `Could not find published todo task ${params.externalId}!`,
  error: (params) =>
    `There was an error loading published todo task ${params.externalId}! Please try again!`,
});
