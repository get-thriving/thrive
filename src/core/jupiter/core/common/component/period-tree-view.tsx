import type { ADate, RecurringTaskPeriod } from "@jupiter/webapi-client";
import { Box } from "@mui/material";
import type { ReactNode } from "react";
import { useLocation } from "react-router";

import { periodLabel } from "#/core/common/period-label";
import type { PeriodTreeNode } from "#/core/common/period-tree";
import { EntityLink } from "#/core/infra/component/entity-card";
import {
  strataColors,
  strataFonts,
} from "#/core/infra/component/strata-tokens";

// How far in each level of the tree sits, in px, past the row's own padding.
const ROW_PADDING = 12;
const INDENT_PER_LEVEL = 14;
const ROW_HEIGHT = "30px";

interface PeriodTreeViewProps<T> {
  /** The DOM id of the tree. An offer to make one is `<id>-create-<period>`. */
  id: string;
  nodes: Array<PeriodTreeNode<T>>;
  today: ADate;
  /** The DOM id of the row of an entity. */
  entityId: (entity: T) => string;
  /** Where the row of an entity leads. */
  entityLink: (entity: T) => string;
  /** What else a row says, small, at its end: kept to one line. */
  entityExtra?: (entity: T) => ReactNode;
  /** Where to make one for a period with nothing in it, if it can be made. */
  createLink?: (node: PeriodTreeNode<T>) => string | undefined;
}

/**
 * Things about periods (journals, time plans) as a tree of years, quarters,
 * months, weeks and days, one flat row each, as the Strata lists are drawn: a
 * small marker, the name, a line under it, and the open one in amber. A period
 * with nothing of its own is a quiet label over what is under it; one that can
 * be made links to making it.
 */
export function PeriodTreeView<T>(props: PeriodTreeViewProps<T>) {
  const location = useLocation();
  return (
    <Box id={props.id}>
      {props.nodes.map((node) => (
        <PeriodTreeBranch
          key={node.key}
          {...props}
          node={node}
          depth={0}
          pathname={location.pathname}
        />
      ))}
    </Box>
  );
}

interface PeriodTreeBranchProps<T> extends PeriodTreeViewProps<T> {
  node: PeriodTreeNode<T>;
  depth: number;
  pathname: string;
}

function PeriodTreeBranch<T>(props: PeriodTreeBranchProps<T>) {
  const { node, depth, today, pathname } = props;
  const label = periodLabel(node.period, node.start, depth === 0);
  const current = node.start <= today && today <= node.end;
  const paddingLeft = `${ROW_PADDING + depth * INDENT_PER_LEVEL}px`;
  const createLink =
    node.entities.length === 0 ? props.createLink?.(node) : undefined;

  return (
    <>
      {node.entities.map((entity) => {
        const link = props.entityLink(entity);
        const open = pathname === link || pathname.startsWith(`${link}/`);
        return (
          <PeriodRow
            key={props.entityId(entity)}
            id={props.entityId(entity)}
            to={link}
            paddingLeft={paddingLeft}
            state={open ? "open" : "normal"}
          >
            <PeriodName period={node.period} label={label} current={current} />
            {props.entityExtra !== undefined && (
              <RowEnd>{props.entityExtra(entity)}</RowEnd>
            )}
          </PeriodRow>
        );
      })}

      {node.entities.length === 0 && createLink !== undefined && (
        <PeriodRow
          id={`${props.id}-create-${node.period}`}
          to={createLink}
          paddingLeft={paddingLeft}
          state="missing"
        >
          <PeriodName period={node.period} label={label} current={current} />
          <RowEnd>
            <Box
              component="span"
              sx={{
                fontFamily: strataFonts.mono,
                fontSize: "10.5px",
                color: strataColors.amber,
              }}
            >
              + Create
            </Box>
          </RowEnd>
        </PeriodRow>
      )}

      {node.entities.length === 0 && createLink === undefined && (
        <Box
          data-period={node.period}
          sx={{
            display: "flex",
            alignItems: "center",
            height: "28px",
            paddingLeft,
            paddingRight: `${ROW_PADDING}px`,
            borderBottom: `1px solid ${strataColors.rowDivider}`,
            fontFamily: strataFonts.mono,
            fontSize: "10px",
            letterSpacing: "0.08em",
            textTransform: "uppercase",
            color: current ? strataColors.textMuted : strataColors.textFaint,
            whiteSpace: "nowrap",
            overflow: "hidden",
            textOverflow: "ellipsis",
          }}
        >
          {label}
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

function PeriodRow(props: {
  id: string;
  to: string;
  paddingLeft: string;
  state: "normal" | "open" | "missing";
  children: ReactNode;
}) {
  const open = props.state === "open";
  const missing = props.state === "missing";
  return (
    <Box
      id={props.id}
      // An item of a list: `e` goes into the list of a section, and then `j`
      // and `k` move between the items and `↵` opens one (ADR 0021).
      data-strata-item=""
      data-state={props.state}
      tabIndex={-1}
      sx={{
        display: "flex",
        alignItems: "center",
        height: ROW_HEIGHT,
        borderBottom: `1px solid ${strataColors.rowDivider}`,
        background: open ? strataColors.amberTint : "transparent",
        boxShadow: open
          ? `inset 2px 0 0 ${strataColors.amber}`
          : "inset 2px 0 0 transparent",
        // The one with the keyboard focus, or the one `j` and `k` were last
        // on, is marked by the same line on its left as the open one.
        "&:focus, &[data-strata-remembered]": {
          outline: "none",
          boxShadow: `inset 2px 0 0 ${strataColors.amber}`,
        },
        "&:hover": {
          background: open
            ? strataColors.amberTint
            : strataColors.rowDividerFaint,
        },
        "& > a": {
          height: "100%",
          padding: 0,
          paddingLeft: props.paddingLeft,
          paddingRight: `${ROW_PADDING}px`,
          gap: "9px",
          color: open
            ? strataColors.textStrong
            : missing
              ? strataColors.textMuted
              : strataColors.text,
        },
        "& > a:visited": {
          color: open
            ? strataColors.textStrong
            : missing
              ? strataColors.textMuted
              : strataColors.text,
        },
      }}
    >
      <EntityLink to={props.to} singleLine dense>
        <Box
          component="span"
          aria-hidden="true"
          sx={{
            flex: "none",
            width: "9px",
            height: "9px",
            boxSizing: "border-box",
            borderRadius: "2px",
            border: `1.5px ${missing ? "dashed" : "solid"} ${
              open ? strataColors.amber : strataColors.textFaint
            }`,
          }}
        />
        {props.children}
      </EntityLink>
    </Box>
  );
}

function RowEnd(props: { children: ReactNode }) {
  return (
    <Box
      sx={{
        display: "flex",
        alignItems: "center",
        gap: "0.25rem",
        marginLeft: "auto",
        minWidth: 0,
        overflow: "hidden",
        flex: "none",
      }}
    >
      {props.children}
    </Box>
  );
}

function PeriodName(props: {
  period: RecurringTaskPeriod;
  label: string;
  current: boolean;
}) {
  return (
    <Box
      component="span"
      data-period={props.period}
      sx={{
        minWidth: 0,
        overflow: "hidden",
        fontSize: "12.5px",
        whiteSpace: "nowrap",
        textOverflow: "ellipsis",
        fontWeight: props.current ? 600 : undefined,
      }}
    >
      {props.label}
    </Box>
  );
}
