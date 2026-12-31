import type {
  EntityId,
  Journal,
  JournalStats,
  ReportPeriodResult,
  Tag,
  UserLight,
} from "@jupiter/webapi-client";
import {
  RecurringTaskPeriod,
  UserFeature,
  WorkspaceFeature,
} from "@jupiter/webapi-client";

import { isWorkspaceFeatureAvailable } from "#/core/workspaces/root";
import { isUserFeatureAvailable } from "#/core/users/root";
import type { TopLevelInfo } from "#/core/infra/top-level-context";
import { EntityNameComponent } from "#/core/common/component/entity-name";
import { EntityCard, EntityLink } from "#/core/infra/component/entity-card";
import { EntityStack } from "#/core/infra/component/entity-stack";
import { JournalSourceTag } from "#/core/apps/journals/component/tag";
import { PeriodTag } from "#/core/common/component/period-tag";
import { TagTag } from "#/core/common/sub/tags/component/tag-tag";
import { UserLightChip } from "#/core/users/components/user-light-chip";

interface JournalStackProps {
  topLevelInfo: TopLevelInfo;
  journals: Array<Journal>;
  journalStatsByJournalRefId?: Map<EntityId, JournalStats>;
  journalTagsByJournalRefId?: Map<EntityId, Array<Tag>>;
  journalOwnersByJournalRefId?: Map<EntityId, UserLight>;
  allowSwipe?: boolean;
  allowMarkNotDone?: boolean;
  onMarkNotDone?: (journal: Journal) => void;
}

export function JournalStack(props: JournalStackProps) {
  return (
    <EntityStack>
      {props.journals.map((journal) => {
        const journalStats = props.journalStatsByJournalRefId?.get(
          journal.ref_id,
        );
        const owner = props.journalOwnersByJournalRefId?.get(journal.ref_id);

        return (
          <EntityCard
            key={`journal-${journal.ref_id}`}
            entityId={`journal-${journal.ref_id}`}
            allowSwipe={props.allowSwipe}
            allowMarkNotDone={props.allowMarkNotDone}
            onMarkNotDone={() =>
              props.onMarkNotDone && props.onMarkNotDone(journal)
            }
          >
            {owner && (
              <UserLightChip
                user={owner}
                currentUserRefId={props.topLevelInfo.user.ref_id}
              />
            )}
            <EntityLink to={`/app/workspace/apps/journals/${journal.ref_id}`}>
              <EntityNameComponent name={journal.name} />
              <JournalSourceTag source={journal.source} />
              <PeriodTag period={journal.period} />
              {props.journalTagsByJournalRefId
                ?.get(journal.ref_id)
                ?.map((tag) => (
                  <TagTag key={tag.ref_id} tag={tag} />
                ))}
              {isUserFeatureAvailable(
                props.topLevelInfo.user,
                UserFeature.GAMIFICATION,
              ) &&
                journalStats && (
                  <GamificationTag
                    period={journal.period}
                    report={journalStats.report}
                  />
                )}
              {journalStats && (
                <>
                  {
                    journalStats.report.global_inbox_tasks_summary.done
                      .total_cnt
                  }{" "}
                  tasks done
                </>
              )}
              {isWorkspaceFeatureAvailable(
                props.topLevelInfo.workspace,
                WorkspaceFeature.BIG_PLANS,
              ) &&
                journalStats && (
                  <>
                    {" "}
                    and {
                      journalStats.report.global_big_plans_summary.done_cnt
                    }{" "}
                    big plans done
                  </>
                )}
            </EntityLink>
          </EntityCard>
        );
      })}
    </EntityStack>
  );
}

interface GamificationTagProps {
  period: RecurringTaskPeriod;
  report: ReportPeriodResult;
}

function GamificationTag({ period, report }: GamificationTagProps) {
  if (!report.user_score_overview) {
    return null;
  }

  switch (period) {
    case RecurringTaskPeriod.DAILY:
      return (
        <>{report.user_score_overview.daily_score.total_score} points from </>
      );
    case RecurringTaskPeriod.WEEKLY:
      return (
        <>{report.user_score_overview.weekly_score.total_score} points from </>
      );
    case RecurringTaskPeriod.MONTHLY:
      return (
        <>{report.user_score_overview.monthly_score.total_score} points from </>
      );
    case RecurringTaskPeriod.QUARTERLY:
      return (
        <>
          {report.user_score_overview.quarterly_score.total_score} points
          from{" "}
        </>
      );
    case RecurringTaskPeriod.YEARLY:
      return (
        <>{report.user_score_overview.yearly_score.total_score} points from </>
      );
  }
}
