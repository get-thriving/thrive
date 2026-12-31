import type {
  EntityId,
  EntityName,
  RecurringTaskPeriod,
} from "@jupiter/webapi-client";
import ArrowDownwardIcon from "@mui/icons-material/ArrowDownward";
import ArrowUpwardIcon from "@mui/icons-material/ArrowUpward";
import { IconButton, Stack } from "@mui/material";

import { EntityNameComponent } from "#/core/common/component/entity-name";
import { moveItem } from "#/core/common/move-item";
import { sortQuestionsByOrder } from "#/core/common/question-order";
import { periodName } from "#/core/common/recurring-task-period";
import { EntityCard, EntityLink } from "#/core/infra/component/entity-card";
import { StandardDivider } from "#/core/infra/component/standard-divider";
import { makeIntent } from "#/core/infra/intent";

interface QuestionListProps {
  // What the cards' ids start with, as `journal-question`.
  idPrefix: string;
  // Where a question is opened, its ref id after a slash.
  linkPrefix: string;
  period: RecurringTaskPeriod;
  questions: Array<{ ref_id: EntityId; name: EntityName }>;
  orderOfQuestions: EntityId[];
  inputsEnabled: boolean;
}

/**
 * The questions of a journal or time plan of one period, in their order, each
 * with buttons that post the order with it moved up or down (`reorder`).
 */
export function QuestionList(props: QuestionListProps) {
  const orderedQuestions = sortQuestionsByOrder(
    props.questions,
    props.orderOfQuestions,
  );
  const orderOfQuestions = orderedQuestions.map((question) => question.ref_id);

  function reorder(index: number, delta: -1 | 1): string {
    return makeIntent("reorder", {
      period: props.period,
      newOrderOfQuestions: moveItem(orderOfQuestions, index, delta),
    });
  }

  return (
    <Stack spacing={1} useFlexGap>
      <StandardDivider
        title={`${periodName(props.period)} Questions`}
        size="small"
      />
      {orderedQuestions.map((question, index) => (
        <EntityCard
          entityId={`${props.idPrefix}-${question.ref_id}`}
          key={`${props.idPrefix}-${question.ref_id}`}
          indent={0}
          extraControls={
            <>
              <IconButton
                id={`${props.idPrefix}-${question.ref_id}-up`}
                aria-label={`Move ${question.name} up`}
                size="medium"
                type="submit"
                name="intent"
                disabled={!props.inputsEnabled}
                value={reorder(index, -1)}
              >
                <ArrowUpwardIcon fontSize="medium" />
              </IconButton>

              <IconButton
                id={`${props.idPrefix}-${question.ref_id}-down`}
                aria-label={`Move ${question.name} down`}
                size="medium"
                type="submit"
                name="intent"
                disabled={!props.inputsEnabled}
                value={reorder(index, 1)}
              >
                <ArrowDownwardIcon fontSize="medium" />
              </IconButton>
            </>
          }
        >
          <EntityLink to={`${props.linkPrefix}/${question.ref_id}`}>
            <EntityNameComponent name={question.name} />
          </EntityLink>
        </EntityCard>
      ))}
    </Stack>
  );
}
