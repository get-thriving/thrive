/** A copy of `refIds` with `refId` taken out if it is in, and put in if not. */
export function toggled(refIds: Set<string>, refId: string): Set<string> {
  const result = new Set(refIds);
  if (result.has(refId)) {
    result.delete(refId);
  } else {
    result.add(refId);
  }
  return result;
}
