import type { EntityId, TimePlanQuestion } from "@jupiter/webapi-client";
import { RecurringTaskPeriod, DocsHelpSubject } from "@jupiter/webapi-client";
import { z } from "zod";
import {
  ActionFunctionArgs,
  LoaderFunctionArgs,
  redirect,
  Form,
  ShouldRevalidateFunction,
  useActionData,
  useNavigation,
} from "react-router";
import { useContext } from "react";
import { parseForm } from "zodix";
import { IconButton, Stack } from "@mui/material";
import ArrowUpwardIcon from "@mui/icons-material/ArrowUpward";
import ArrowDownwardIcon from "@mui/icons-material/ArrowDownward";

import {
  TIME_PLAN_QUESTION_PERIOD_DISPLAY_ORDER,
  shiftQuestionDownInList,
  shiftQuestionUpInList,
  sortQuestionsByOrder,
} from "#/core/apps/time_plans/sub/question/root";
import { periodName } from "#/core/common/recurring-task-period";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import { GlobalError } from "#/core/infra/component/errors";
import { makeBranchErrorBoundary } from "#/core/infra/component/error-boundary";
import { EntityNoNothingCard } from "#/core/infra/component/entity-no-nothing-card";
import { StandardDivider } from "#/core/infra/component/standard-divider";
import { EntityCard, EntityLink } from "#/core/infra/component/entity-card";
import { NestingAwareBlock } from "#/core/infra/component/layout/nesting-aware-block";
import { NestedOutlet } from "#/core/infra/component/layout/nested-outlet";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import {
  NavSingle,
  SectionActions,
} from "#/core/infra/component/section-actions";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
import { EntityNameComponent } from "#/core/common/component/entity-name";
import { handleActionApiError } from "#/core/infra/errors.server";
import { useLoaderDataSafeForAnimation } from "#/core/infra/component/use-loader-data-for-animation";
import { standardShouldRevalidate } from "#/core/infra/should-revalidate";
import { getLoggedInApiClient } from "#/core/infra/api-clients.server";
import { getIntent, makeIntent } from "#/core/infra/intent";

const ParamsSchema = z.object({});

const UpdateFormSchema = z.object({
  intent: z.string(),
});

export const handle = {
  displayType: DisplayType.BRANCH,
  label: "Questions",
};

export async function loader({ request }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);

  const questionsResponse = await apiClient.timePlans.timePlanQuestionFind({
    allow_archived: false,
  });

  return {
    questions: questionsResponse.questions,
    orderOfQuestions: questionsResponse.order_of_questions,
  };
}

export async function action({ request }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const form = await parseForm(request, UpdateFormSchema);

  const { intent, args } = getIntent<{
    period: RecurringTaskPeriod;
    newOrderOfQuestions: EntityId[];
  }>(form.intent);

  try {
    switch (intent) {
      case "reorder": {
        if (!args?.period || !args?.newOrderOfQuestions) {
          throw new Response("Missing required arguments", { status: 400 });
        }

        await apiClient.timePlans.timePlanQuestionReorder({
          period: args.period,
          order_of_questions: args.newOrderOfQuestions,
        });

        return redirect("/app/workspace/apps/time-plans/questions");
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

export default function TimePlanQuestions() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const actionData = useActionData<typeof action>();
  const navigation = useNavigation();
  const inputsEnabled = navigation.state === "idle";
  const topLevelInfo = useContext(TopLevelInfoContext);

  const periods = TIME_PLAN_QUESTION_PERIOD_DISPLAY_ORDER.filter((period) =>
    loaderData.questions.some((question) => question.period === period),
  );

  return (
    <EntityPanel
      kind="branch"
      key={"time-plans/questions"}
      returnLocation="/app/workspace/apps/time-plans"
      inputsEnabled={inputsEnabled}
      actions={
        <SectionActions
          id="time-plan-questions-actions"
          topLevelInfo={topLevelInfo}
          inputsEnabled={inputsEnabled}
          actions={[
            NavSingle({
              id: "branch-new-leaf-entity",
              text: "New",
              link: "/app/workspace/apps/time-plans/questions/new",
            }),
          ]}
        />
      }
    >
      <NestingAwareBlock>
        <GlobalError actionResult={actionData} />
        <Form method="post">
          <Stack spacing={2} useFlexGap>
            {loaderData.questions.length === 0 && (
              <EntityNoNothingCard
                title="You Have To Start Somewhere"
                message="There are no standard time plan questions yet. Add one and it'll show up here, grouped by period."
                newEntityLocations="/app/workspace/apps/time-plans/questions/new"
                helpSubject={DocsHelpSubject.TIME_PLANS}
              />
            )}

            {periods.map((period) => (
              <QuestionList
                key={period}
                period={period}
                questions={loaderData.questions.filter(
                  (question) => question.period === period,
                )}
                orderOfQuestions={loaderData.orderOfQuestions[period] ?? []}
                inputsEnabled={inputsEnabled}
              />
            ))}
          </Stack>
        </Form>
      </NestingAwareBlock>

      <NestedOutlet />
    </EntityPanel>
  );
}

export const ErrorBoundary = makeBranchErrorBoundary(
  "/app/workspace/apps/time-plans",
  ParamsSchema,
  {
    notFound: () => `Could not find the time plan questions!`,
    error: () =>
      `There was an error loading the time plan questions! Please try again!`,
  },
);

interface QuestionListProps {
  period: RecurringTaskPeriod;
  questions: TimePlanQuestion[];
  orderOfQuestions: EntityId[];
  inputsEnabled: boolean;
}

function QuestionList(props: QuestionListProps) {
  const orderedQuestions = sortQuestionsByOrder(
    props.questions,
    props.orderOfQuestions,
  );
  const orderOfQuestions = orderedQuestions.map((question) => question.ref_id);

  return (
    <Stack spacing={1} useFlexGap>
      <StandardDivider
        title={`${periodName(props.period)} Questions`}
        size="small"
      />
      {orderedQuestions.map((question) => (
        <EntityCard
          entityId={`time-plan-question-${question.ref_id}`}
          key={`time-plan-question-${question.ref_id}`}
          indent={0}
          extraControls={
            <>
              <IconButton
                id={`time-plan-question-${question.ref_id}-up`}
                size="medium"
                type="submit"
                name="intent"
                disabled={!props.inputsEnabled}
                value={makeIntent("reorder", {
                  period: props.period,
                  newOrderOfQuestions: shiftQuestionUpInList(
                    question,
                    orderOfQuestions,
                  ),
                })}
              >
                <ArrowUpwardIcon fontSize="medium" />
              </IconButton>

              <IconButton
                id={`time-plan-question-${question.ref_id}-down`}
                size="medium"
                type="submit"
                name="intent"
                disabled={!props.inputsEnabled}
                value={makeIntent("reorder", {
                  period: props.period,
                  newOrderOfQuestions: shiftQuestionDownInList(
                    question,
                    orderOfQuestions,
                  ),
                })}
              >
                <ArrowDownwardIcon fontSize="medium" />
              </IconButton>
            </>
          }
        >
          <EntityLink
            to={`/app/workspace/apps/time-plans/questions/${question.ref_id}`}
          >
            <EntityNameComponent name={question.name} />
          </EntityLink>
        </EntityCard>
      ))}
    </Stack>
  );
}
