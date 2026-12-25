import { parseEntityLink } from "#/core/common/entity-link";

/** Parsed ``EntityLink`` string from the API (``theType:purpose:refId``). */
export type ParsedNoteOwner = {
  theType: string;
  refId: string;
  purpose: string;
};

export function parseNoteOwner(owner: string): ParsedNoteOwner {
  try {
    return parseEntityLink(owner);
  } catch {
    throw new Error(`Invalid note owner link: ${owner}`);
  }
}
