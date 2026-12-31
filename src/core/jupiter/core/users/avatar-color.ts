// Dark enough for white letters on them.
const AVATAR_COLORS = [
  "#1976d2",
  "#388e3c",
  "#d32f2f",
  "#7b1fa2",
  "#f57c00",
  "#0097a7",
  "#5d4037",
  "#c2185b",
  "#455a64",
  "#303f9f",
] as const;

/**
 * The colour behind the initials of someone who has no picture.
 *
 * It comes from their name, so it is the same wherever and whenever they are
 * shown, and people with different names mostly get different ones.
 */
export function avatarColorOf(name: string): string {
  let hash = 0;
  for (const letter of name) {
    hash = (hash * 31 + (letter.codePointAt(0) ?? 0)) >>> 0;
  }
  return AVATAR_COLORS[hash % AVATAR_COLORS.length];
}
