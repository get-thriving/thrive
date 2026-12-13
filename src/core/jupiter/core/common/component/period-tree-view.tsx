import type { ADate, RecurringTaskPeriod } from "@jupiter/webapi-client";
import { Box, Stack, Typography } from "@mui/material";
import type { ReactNode } from "react";

import { periodLabel } from "#/core/common/period-label";
import type { PeriodTreeNode } from "#/core/common/period-tree";
import { SlimChip } from "#/core/infra/component/chips";
import { EntityCard, EntityLink } from "#/core/infra/component/entity-card";

// How far in each level of the tree sits, in rem.
const INDENT_PER_LEVEL = 1.25;

interface PeriodTreeViewProps<T> {
  /** The DOM id of the tree. An offer to make one is `<id>-create-<period>`. */
  id: string;
  nodes: Array<PeriodTreeNode<T>>;
  today: ADate;
  /** The DOM id of the row of an entity. */
  entityId: (entity: T) => string;
  /** Where the row of an entity leads. */
  entityLink: (entity: T) => string;
  /** What else a row says, in small tags after the name: kept to one line. */
  entityExtra?: (entity: T) => ReactNode;
  /** Where to make one for a period with nothing in it, if it can be made. */
  createLink?: (node: PeriodTreeNode<T>) => string | undefined;
}

/**
 * Things about periods (journals, time plans) as a tree of years, quarters,
 * months, weeks and days, one line each. A period with nothing of its own is
 * named, quietly, to hold what is under it; one that can be made links to
 * making it.
 */
export function PeriodTreeView<T>(props: PeriodTreeViewProps<T>) {
  return (
    <Stack id={props.id} spacing={0.75}>
      {props.nodes.map((node) => (
        <PeriodTreeBranch key={node.key} {...props} node={node} depth={0} />
      ))}
    </Stack>
  );
}

interface PeriodTreeBranchProps<T> extends PeriodTreeViewProps<T> {
  node: PeriodTreeNode<T>;
  depth: number;
}

function PeriodTreeBranch<T>(props: PeriodTreeBranchProps<T>) {
  const { node, depth, today } = props;
  const label = periodLabel(node.period, node.start, node.end, depth === 0);
  const current = node.start <= today && today <= node.end;
  const indent = depth * INDENT_PER_LEVEL;
  const createLink =
    node.entities.length === 0 ? props.createLink?.(node) : undefined;

  return (
    <>
      {node.entities.map((entity) => (
        <EntityCard
          key={props.entityId(entity)}
          entityId={props.entityId(entity)}
          indent={indent}
        >
          <EntityLink to={props.entityLink(entity)} singleLine dense>
            <PeriodName period={node.period} label={label} current={current} />
            {props.entityExtra !== undefined && (
              <Box
                sx={{
                  display: "flex",
                  alignItems: "center",
                  gap: "0.25rem",
                  minWidth: 0,
                  overflow: "hidden",
                }}
              >
                {props.entityExtra(entity)}
              </Box>
            )}
          </EntityLink>
        </EntityCard>
      ))}

      {node.entities.length === 0 && createLink !== undefined && (
        <EntityCard
          entityId={`${props.id}-create-${node.period}`}
          indent={indent}
        >
          <EntityLink to={createLink} singleLine dense>
            <PeriodName
              period={node.period}
              label={label}
              current={current}
              muted
            />
            <SlimChip label="Create" color="primary" variant="outlined" />
          </EntityLink>
        </EntityCard>
      )}

      {node.entities.length === 0 && createLink === undefined && (
        <Box sx={{ marginLeft: `${indent}rem`, padding: "2px 12px" }}>
          <PeriodName
            period={node.period}
            label={label}
            current={current}
            muted
          />
        </Box>
      )}

      {node.children.map((child) => (
        <PeriodTreeBranch
          key={child.key}
          {...props}
          node={child}
          depth={depth + 1}
        />
      ))}
    </>
  );
}

function PeriodName(props: {
  period: RecurringTaskPeriod;
  label: string;
  current: boolean;
  muted?: boolean;
}) {
  return (
    <Typography
      noWrap
      data-period={props.period}
      color={props.muted ? "text.secondary" : undefined}
      sx={{
        fontSize: "inherit",
        fontWeight: props.current ? 600 : undefined,
        flexShrink: 0,
      }}
    >
      {props.label}
    </Typography>
  );
}
