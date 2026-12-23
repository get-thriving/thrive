import type {
  Contact,
  EntityId,
  Location,
  NamedEntityTag,
  SearchResult,
  Tag,
} from "@jupiter/webapi-client";
import { AppShell } from "@jupiter/webapi-client";
import {
  Backspace as BackspaceIcon,
  Close as CloseIcon,
  Search as SearchIcon,
  Tune as TuneIcon,
} from "@mui/icons-material";
import {
  Box,
  Collapse,
  Dialog,
  IconButton,
  InputAdornment,
  LinearProgress,
  Stack,
  TextField,
} from "@mui/material";
import { useFetcher } from "react-router";
import { useContext, useEffect, useRef, useState } from "react";
import type { KeyboardEvent as ReactKeyboardEvent } from "react";

import type { ActionResult } from "#/core/infra/action-result";
import { isNoErrorSomeData } from "#/core/infra/action-result";
import { GlobalError } from "#/core/infra/component/errors";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
import { FrontDoorInfoContext } from "#/core/infra/frontdoor-info-context";
import { ContactsFilterPicker } from "#/core/common/sub/contacts/component/contacts-filter-picker";
import { LocationsFilterPicker } from "#/core/common/sub/locations/component/locations-filter-picker";
import { TagsFilterPicker } from "#/core/common/sub/tags/component/tags-filter-picker";
import { strataColors } from "#/core/infra/component/strata-tokens";
import { useStrataKeyBindings } from "#/core/infra/component/use-strata-key-bindings";
import { useBigScreen } from "#/core/infra/component/use-big-screen";
import { strataSearchKey } from "#/core/infra/strata/strata-search-key";
import { SearchToolFilterFields } from "#/core/common/sub/search/components/search-tool-filter-fields";
import { SearchToolResults } from "#/core/common/sub/search/components/search-tool-results";

const WORKSPACE_SEARCH_DEFAULT_LIMIT = 30;

type WorkspaceSearchInstantPayload = {
  query: string | undefined;
  limit: string | undefined;
  offset: string | undefined;
  includeArchived: boolean;
  filterEntityTags: NamedEntityTag[] | undefined;
  filterTagRefIds: EntityId[] | undefined;
  filterContactRefIds: EntityId[] | undefined;
  filterLocationRefIds: EntityId[] | undefined;
  filterCreatedTimeAfter: string | undefined;
  filterCreatedTimeBefore: string | undefined;
  filterLastModifiedTimeAfter: string | undefined;
  filterLastModifiedTimeBefore: string | undefined;
  filterArchivedTimeAfter: string | undefined;
  filterArchivedTimeBefore: string | undefined;
  result: SearchResult | undefined;
};

type WorkspaceSearchInstantResponse =
  ActionResult<WorkspaceSearchInstantPayload>;

const WORKSPACE_SEARCH_INSTANT_ROUTE = "/app/workspace/core/search-instant";

const SEARCH_INPUT_DEBOUNCE_MS = 300;

interface SearchWidgetProps {
  allTags: Array<Tag>;
  allContacts: Array<Contact>;
  /** Control the dialog from outside, e.g. a command bar. Uncontrolled if unset. */
  open?: boolean;
  onOpenChange?: (open: boolean) => void;
  /** Hide the search icon, when something else opens the dialog. */
  hideTrigger?: boolean;
}

export function SearchWidget({
  allTags,
  allContacts,
  open: controlledOpen,
  onOpenChange,
  hideTrigger,
}: SearchWidgetProps) {
  const topLevelInfo = useContext(TopLevelInfoContext);
  const frontDoorInfo = useContext(FrontDoorInfoContext);
  const isMobileAppShell = frontDoorInfo.appShell === AppShell.MOBILE_CAPACITOR;
  const isBigScreen = useBigScreen();
  const keyBindings = useStrataKeyBindings();
  const searchFetcher = useFetcher<WorkspaceSearchInstantResponse>();
  const resultsRef = useRef<HTMLDivElement>(null);

  const [internalOpen, setInternalOpen] = useState(false);
  const open = controlledOpen ?? internalOpen;
  const setOpen = (value: boolean) => {
    if (onOpenChange) {
      onOpenChange(value);
    } else {
      setInternalOpen(value);
    }
  };
  const [filtersOpen, setFiltersOpen] = useState(false);

  const [searchQuery, setSearchQuery] = useState("");
  const [searchLimit, setSearchLimit] = useState<string | undefined>(undefined);
  const [searchOffset, setSearchOffset] = useState(0);
  const [searchIncludeArchived, setSearchIncludeArchived] = useState(false);
  const [searchFilterEntityTags, setSearchFilterEntityTags] = useState<
    NamedEntityTag[]
  >([]);
  const [searchFilterTagRefIds, setSearchFilterTagRefIds] = useState<
    EntityId[]
  >([]);
  const [searchFilterContactRefIds, setSearchFilterContactRefIds] = useState<
    EntityId[]
  >([]);
  const [searchFilterLocations, setSearchFilterLocations] = useState<
    Location[]
  >([]);
  const [searchFilterCreatedTimeAfter, setSearchFilterCreatedTimeAfter] =
    useState<string | undefined>(undefined);
  const [searchFilterCreatedTimeBefore, setSearchFilterCreatedTimeBefore] =
    useState<string | undefined>(undefined);
  const [
    searchFilterLastModifiedTimeAfter,
    setSearchFilterLastModifiedTimeAfter,
  ] = useState<string | undefined>(undefined);
  const [
    searchFilterLastModifiedTimeBefore,
    setSearchFilterLastModifiedTimeBefore,
  ] = useState<string | undefined>(undefined);
  const [searchFilterArchivedTimeAfter, setSearchFilterArchivedTimeAfter] =
    useState<string | undefined>(undefined);
  const [searchFilterArchivedTimeBefore, setSearchFilterArchivedTimeBefore] =
    useState<string | undefined>(undefined);

  useEffect(() => {
    if (!open) {
      return;
    }
    const handle = window.setTimeout(() => {
      searchFetcher.load(
        buildSearchInstantUrl({
          searchQuery,
          searchLimit,
          searchOffset,
          searchIncludeArchived,
          searchFilterEntityTags,
          searchFilterTagRefIds,
          searchFilterContactRefIds,
          searchFilterLocationRefIds: searchFilterLocations.map(
            (location) => location.ref_id,
          ),
          searchFilterCreatedTimeAfter,
          searchFilterCreatedTimeBefore,
          searchFilterLastModifiedTimeAfter,
          searchFilterLastModifiedTimeBefore,
          searchFilterArchivedTimeAfter,
          searchFilterArchivedTimeBefore,
        }),
      );
    }, SEARCH_INPUT_DEBOUNCE_MS);
    return () => window.clearTimeout(handle);
    // `searchFetcher` from `useFetcher` is stable; listing it triggers redundant runs.
    // eslint-disable-next-line react-hooks/exhaustive-deps -- searchFetcher.load only
  }, [
    open,
    searchQuery,
    searchLimit,
    searchOffset,
    searchIncludeArchived,
    searchFilterEntityTags,
    searchFilterTagRefIds,
    searchFilterContactRefIds,
    searchFilterLocations,
    searchFilterCreatedTimeAfter,
    searchFilterCreatedTimeBefore,
    searchFilterLastModifiedTimeAfter,
    searchFilterLastModifiedTimeBefore,
    searchFilterArchivedTimeAfter,
    searchFilterArchivedTimeBefore,
  ]);

  useEffect(() => {
    if (!open) {
      return;
    }
    const id = window.requestAnimationFrame(() => {
      focusQuery();
    });
    // Whatever takes the focus away while the dialog is up (the columns behind
    // it settling as data arrives, say) leaves it on the dialog's own frame, as
    // the dialog keeps it inside; there is nothing to type in there, so it goes
    // back to the query.
    function handleFocusIn(event: FocusEvent) {
      const target = event.target;
      if (
        target instanceof HTMLElement &&
        (target.matches("[role='presentation'], [role='dialog']") ||
          target.classList.contains("MuiDialog-container")) &&
        target.querySelector("[data-strata-search]") !== null
      ) {
        focusQuery();
      }
    }
    document.addEventListener("focusin", handleFocusIn);
    return () => {
      window.cancelAnimationFrame(id);
      document.removeEventListener("focusin", handleFocusIn);
    };
  }, [open]);

  const handleClose = () => {
    setOpen(false);
    setFiltersOpen(false);
    setSearchOffset(0);
  };

  const handleClearQuery = () => {
    setSearchOffset(0);
    setSearchQuery("");
    focusQuery();
  };

  // `Enter` or `↓` in the query goes into the results. Among them the keys are
  // the user's own for the actions of the same name (ADR 0021): next and
  // previous move along them, open opens the one that has the focus, and find
  // goes back up to the query, as `previous` does from the first; `↓` and `↑`
  // always move. The footer says which they are (`data-strata-search*` mark the
  // dialog and its results for it).
  const handleKeyDown = (event: ReactKeyboardEvent) => {
    const target = event.target as HTMLElement;
    const inQuery = target.dataset?.searchQuery === "true";
    // The handler is on the dialog, so it also hears the menus the filters open
    // (they are portals) and the dialog itself when the focus fell back to it;
    // the menus keep their keys.
    if (
      !inQuery &&
      target.closest?.(
        "input, textarea, select, [contenteditable='true'], [role='listbox'], [role='menu'], [role='option'], [role='menuitem']",
      ) != null
    ) {
      return;
    }
    if (event.nativeEvent.isComposing) {
      return;
    }
    const key = strataSearchKey(event, inQuery, keyBindings);
    if (key === null) {
      return;
    }
    const links = Array.from(
      resultsRef.current?.querySelectorAll<HTMLAnchorElement>("a[href]") ?? [],
    );
    const at = links.findIndex((link) => link.contains(target));
    const go = (index: number) => {
      event.preventDefault();
      links[index].focus({ preventScroll: true });
      links[index].scrollIntoView({ block: "nearest" });
    };
    switch (key) {
      case "into":
        if (links.length > 0) {
          go(0);
        }
        return;
      case "next":
        if (links.length > 0) {
          go(Math.min(at + 1, links.length - 1));
        }
        return;
      case "previous":
        if (at > 0) {
          go(at - 1);
        } else {
          event.preventDefault();
          focusQuery();
        }
        return;
      case "open":
        if (at >= 0) {
          event.preventDefault();
          links[at].click();
        }
        return;
      case "query":
        event.preventDefault();
        focusQuery();
        return;
    }
  };

  const inputsEnabled = searchFetcher.state === "idle";

  const instantAction = searchFetcher.data as
    WorkspaceSearchInstantResponse | undefined;

  const limitAsked =
    instantAction !== undefined &&
    isNoErrorSomeData(instantAction) &&
    instantAction.data.limit
      ? parseInt(instantAction.data.limit, 10)
      : WORKSPACE_SEARCH_DEFAULT_LIMIT;

  return (
    <>
      {!hideTrigger && (
        <IconButton
          id="open-instant-search"
          size="large"
          color="inherit"
          onClick={() => setOpen(true)}
          aria-label="Open search"
        >
          <SearchIcon />
        </IconButton>
      )}

      <Dialog
        open={open}
        onClose={handleClose}
        onKeyDown={handleKeyDown}
        fullWidth
        fullScreen={!isBigScreen}
        maxWidth={false}
        slotProps={{
          paper: {
            elevation: 8,
            sx: {
              position: "fixed",
              display: "flex",
              flexDirection: "column",
              overflow: "hidden",
              m: isBigScreen ? "2rem" : 0,
              // Full screen on a small screen, as ``useBigScreen`` decides;
              // a box in the middle on a big one.
              width: isBigScreen ? "min(56rem, calc(100vw - 4rem))" : undefined,
              height: isBigScreen
                ? "min(80vh, calc(100 * var(--vh, 1vh) - 4rem))"
                : undefined,
            },
          },
        }}
      >
        <Box
          data-strata-search="true"
          sx={{
            position: "relative",
            p: 2,
            pt: isMobileAppShell ? "4rem" : 2,
            display: "flex",
            flexDirection: "column",
            minHeight: 0,
            flex: 1,
          }}
        >
          {searchFetcher.state !== "idle" && (
            <LinearProgress
              sx={{
                position: "absolute",
                top: 0,
                left: 0,
                right: 0,
                borderTopLeftRadius: 1,
                borderTopRightRadius: 1,
              }}
            />
          )}

          <Box sx={{ mb: 1 }}>
            {/* Mobile row 1: close button + search bar */}
            <Stack
              direction="row"
              spacing={1}
              sx={{
                alignItems: "center",
                display: isBigScreen ? "none" : "flex",
                mb: 1,
              }}
            >
              <TextField
                fullWidth
                size="small"
                label="Query"
                placeholder="Search…"
                value={searchQuery}
                onChange={(e) => {
                  setSearchOffset(0);
                  setSearchQuery(e.target.value);
                }}
                slotProps={{
                  input: {
                    startAdornment: (
                      <InputAdornment position="start">
                        <SearchIcon fontSize="small" color="action" />
                      </InputAdornment>
                    ),
                  },
                  htmlInput: {
                    "data-search-query": "true",
                    // The browser's own list of suggestions (addresses and the
                    // like) would take `↓` and `↵` before the results do.
                    autoComplete: "off",
                    autoCorrect: "off",
                    autoCapitalize: "off",
                    spellCheck: false,
                  },
                }}
              />
              <IconButton
                id="instant-search-clear-query-small"
                aria-label="Clear search query"
                disabled={searchQuery === ""}
                onClick={handleClearQuery}
              >
                <BackspaceIcon />
              </IconButton>
              <IconButton
                id="instant-search-close-small"
                aria-label="Close search"
                onClick={handleClose}
              >
                <CloseIcon />
              </IconButton>
            </Stack>

            {/* Mobile row 2: tags + contacts + locations + settings */}
            <Stack
              direction="row"
              spacing={1}
              sx={{
                alignItems: "center",
                display: isBigScreen ? "none" : "flex",
                flexWrap: "wrap",
              }}
            >
              <Box sx={{ flex: "1 1 auto", minWidth: 0 }}>
                <TagsFilterPicker
                  allTags={allTags}
                  value={searchFilterTagRefIds}
                  onChange={(next) => {
                    setSearchOffset(0);
                    setSearchFilterTagRefIds(next);
                  }}
                  inputsEnabled={inputsEnabled}
                  label="Tags"
                  size="small"
                />
              </Box>
              <Box sx={{ flex: "1 1 auto", minWidth: 0 }}>
                <ContactsFilterPicker
                  allContacts={allContacts}
                  value={searchFilterContactRefIds}
                  onChange={(next) => {
                    setSearchOffset(0);
                    setSearchFilterContactRefIds(next);
                  }}
                  inputsEnabled={inputsEnabled}
                  label="Contacts"
                  size="small"
                />
              </Box>
              <Box sx={{ flex: "1 1 auto", minWidth: 0 }}>
                <LocationsFilterPicker
                  value={searchFilterLocations}
                  onChange={(next) => {
                    setSearchOffset(0);
                    setSearchFilterLocations(next);
                  }}
                  inputsEnabled={inputsEnabled}
                  label="Locations"
                  size="small"
                />
              </Box>
              <IconButton
                id="instant-search-filters-small"
                aria-label="Search filters"
                color={filtersOpen ? "primary" : "default"}
                onClick={() => setFiltersOpen((s) => !s)}
              >
                <TuneIcon />
              </IconButton>
            </Stack>

            {/* Desktop: single row */}
            <Stack
              direction="row"
              spacing={1}
              sx={{
                alignItems: "center",
                display: isBigScreen ? "flex" : "none",
              }}
            >
              <TextField
                fullWidth
                size="small"
                label="Query"
                placeholder="Search…"
                value={searchQuery}
                onChange={(e) => {
                  setSearchOffset(0);
                  setSearchQuery(e.target.value);
                }}
                slotProps={{
                  input: {
                    startAdornment: (
                      <InputAdornment position="start">
                        <SearchIcon fontSize="small" color="action" />
                      </InputAdornment>
                    ),
                  },
                  htmlInput: {
                    "data-search-query": "true",
                    // The browser's own list of suggestions (addresses and the
                    // like) would take `↓` and `↵` before the results do.
                    autoComplete: "off",
                    autoCorrect: "off",
                    autoCapitalize: "off",
                    spellCheck: false,
                  },
                }}
              />
              <Box
                sx={{
                  minWidth: 140,
                  maxWidth: 220,
                  flex: "1 1 auto",
                }}
              >
                <TagsFilterPicker
                  allTags={allTags}
                  value={searchFilterTagRefIds}
                  onChange={(next) => {
                    setSearchOffset(0);
                    setSearchFilterTagRefIds(next);
                  }}
                  inputsEnabled={inputsEnabled}
                  label="Tags"
                  size="small"
                />
              </Box>
              <Box
                sx={{
                  minWidth: 140,
                  maxWidth: 220,
                  flex: "1 1 auto",
                }}
              >
                <ContactsFilterPicker
                  allContacts={allContacts}
                  value={searchFilterContactRefIds}
                  onChange={(next) => {
                    setSearchOffset(0);
                    setSearchFilterContactRefIds(next);
                  }}
                  inputsEnabled={inputsEnabled}
                  label="Contacts"
                  size="small"
                />
              </Box>
              <Box
                sx={{
                  minWidth: 140,
                  maxWidth: 220,
                  flex: "1 1 auto",
                }}
              >
                <LocationsFilterPicker
                  value={searchFilterLocations}
                  onChange={(next) => {
                    setSearchOffset(0);
                    setSearchFilterLocations(next);
                  }}
                  inputsEnabled={inputsEnabled}
                  label="Locations"
                  size="small"
                />
              </Box>
              <IconButton
                id="instant-search-filters"
                aria-label="Search filters"
                color={filtersOpen ? "primary" : "default"}
                onClick={() => setFiltersOpen((s) => !s)}
              >
                <TuneIcon />
              </IconButton>
              <IconButton
                id="instant-search-clear-query"
                aria-label="Clear search query"
                disabled={searchQuery === ""}
                onClick={handleClearQuery}
              >
                <BackspaceIcon />
              </IconButton>
              <IconButton
                id="instant-search-close"
                aria-label="Close search"
                onClick={handleClose}
              >
                <CloseIcon />
              </IconButton>
            </Stack>
          </Box>

          <GlobalError actionResult={instantAction} />

          <Collapse in={filtersOpen}>
            <Box sx={{ py: 1, maxHeight: "40vh", overflow: "auto" }}>
              <SearchToolFilterFields
                topLevelInfo={topLevelInfo}
                isBigScreen={isBigScreen}
                inputsEnabled={inputsEnabled}
                actionResult={instantAction}
                searchLimit={searchLimit}
                setSearchLimit={(v) => {
                  setSearchOffset(0);
                  setSearchLimit(v);
                }}
                searchIncludeArchived={searchIncludeArchived}
                setSearchIncludeArchived={(v) => {
                  setSearchOffset(0);
                  setSearchIncludeArchived(v);
                }}
                searchFilterEntityTags={searchFilterEntityTags}
                setSearchFilterEntityTags={(v) => {
                  setSearchOffset(0);
                  setSearchFilterEntityTags(v);
                }}
                searchFilterCreatedTimeAfter={searchFilterCreatedTimeAfter}
                setSearchFilterCreatedTimeAfter={(v) => {
                  setSearchOffset(0);
                  setSearchFilterCreatedTimeAfter(v);
                }}
                searchFilterCreatedTimeBefore={searchFilterCreatedTimeBefore}
                setSearchFilterCreatedTimeBefore={(v) => {
                  setSearchOffset(0);
                  setSearchFilterCreatedTimeBefore(v);
                }}
                searchFilterLastModifiedTimeAfter={
                  searchFilterLastModifiedTimeAfter
                }
                setSearchFilterLastModifiedTimeAfter={(v) => {
                  setSearchOffset(0);
                  setSearchFilterLastModifiedTimeAfter(v);
                }}
                searchFilterLastModifiedTimeBefore={
                  searchFilterLastModifiedTimeBefore
                }
                setSearchFilterLastModifiedTimeBefore={(v) => {
                  setSearchOffset(0);
                  setSearchFilterLastModifiedTimeBefore(v);
                }}
                searchFilterArchivedTimeAfter={searchFilterArchivedTimeAfter}
                setSearchFilterArchivedTimeAfter={(v) => {
                  setSearchOffset(0);
                  setSearchFilterArchivedTimeAfter(v);
                }}
                searchFilterArchivedTimeBefore={searchFilterArchivedTimeBefore}
                setSearchFilterArchivedTimeBefore={(v) => {
                  setSearchOffset(0);
                  setSearchFilterArchivedTimeBefore(v);
                }}
              />
            </Box>
          </Collapse>

          <Box
            ref={resultsRef}
            data-strata-search-results="true"
            sx={{
              flex: 1,
              minHeight: 0,
              overflow: "auto",
              pt: 1,
              // The result with the focus is marked as the item of a list is
              // (`EntityCard`): a line of amber on its left.
              "& a[href]:focus, & a[href]:focus-visible": { outline: "none" },
              "& [data-strata-item]:focus-within": {
                boxShadow: `inset 2px 0 0 ${strataColors.amber}`,
                backgroundColor: strataColors.panel,
              },
            }}
          >
            {instantAction !== undefined &&
              isNoErrorSomeData(instantAction) &&
              instantAction.data.result && (
                <SearchToolResults
                  topLevelInfo={topLevelInfo}
                  result={instantAction.data.result}
                  pageSize={limitAsked}
                  resultOffset={searchOffset}
                  onResultOffsetChange={setSearchOffset}
                  onNavigateFromResult={handleClose}
                />
              )}
          </Box>
        </Box>
      </Dialog>
    </>
  );
}

/**
 * The query field that is on screen: the dialog has one for a small screen and
 * one for a big one, and only one of them is shown.
 */
function focusQuery() {
  const shown = Array.from(
    document.querySelectorAll<HTMLInputElement>("input[data-search-query]"),
  ).find((input) => input.offsetParent !== null);
  shown?.focus();
}

function buildSearchInstantUrl(state: {
  searchQuery: string;
  searchLimit: string | undefined;
  searchOffset: number;
  searchIncludeArchived: boolean;
  searchFilterEntityTags: NamedEntityTag[];
  searchFilterTagRefIds: EntityId[];
  searchFilterContactRefIds: EntityId[];
  searchFilterLocationRefIds: EntityId[];
  searchFilterCreatedTimeAfter: string | undefined;
  searchFilterCreatedTimeBefore: string | undefined;
  searchFilterLastModifiedTimeAfter: string | undefined;
  searchFilterLastModifiedTimeBefore: string | undefined;
  searchFilterArchivedTimeAfter: string | undefined;
  searchFilterArchivedTimeBefore: string | undefined;
}): string {
  const params = new URLSearchParams();
  const q = state.searchQuery.trim();
  if (q !== "") {
    params.set("query", q);
  }
  if (state.searchLimit !== undefined && state.searchLimit !== "") {
    params.set("limit", state.searchLimit);
  }
  if (state.searchOffset > 0) {
    params.set("offset", String(state.searchOffset));
  }
  if (state.searchIncludeArchived) {
    params.set("includeArchived", "on");
  }
  if (state.searchFilterEntityTags.length > 0) {
    params.set("filterEntityTags", state.searchFilterEntityTags.join(","));
  }
  if (state.searchFilterTagRefIds.length > 0) {
    params.set("filterTagRefIds", state.searchFilterTagRefIds.join(","));
  }
  if (state.searchFilterContactRefIds.length > 0) {
    params.set(
      "filterContactRefIds",
      state.searchFilterContactRefIds.join(","),
    );
  }
  if (state.searchFilterLocationRefIds.length > 0) {
    params.set(
      "filterLocationRefIds",
      state.searchFilterLocationRefIds.join(","),
    );
  }
  if (state.searchFilterCreatedTimeAfter) {
    params.set("filterCreatedTimeAfter", state.searchFilterCreatedTimeAfter);
  }
  if (state.searchFilterCreatedTimeBefore) {
    params.set("filterCreatedTimeBefore", state.searchFilterCreatedTimeBefore);
  }
  if (state.searchFilterLastModifiedTimeAfter) {
    params.set(
      "filterLastModifiedTimeAfter",
      state.searchFilterLastModifiedTimeAfter,
    );
  }
  if (state.searchFilterLastModifiedTimeBefore) {
    params.set(
      "filterLastModifiedTimeBefore",
      state.searchFilterLastModifiedTimeBefore,
    );
  }
  if (state.searchFilterArchivedTimeAfter) {
    params.set("filterArchivedTimeAfter", state.searchFilterArchivedTimeAfter);
  }
  if (state.searchFilterArchivedTimeBefore) {
    params.set(
      "filterArchivedTimeBefore",
      state.searchFilterArchivedTimeBefore,
    );
  }
  const qs = params.toString();
  return qs.length > 0
    ? `${WORKSPACE_SEARCH_INSTANT_ROUTE}?${qs}`
    : WORKSPACE_SEARCH_INSTANT_ROUTE;
}
