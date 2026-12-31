/**
 * The letters that stand for someone who has no picture.
 *
 * The first letter of their first and last names, or the first letter of the
 * one name they have. Letters are counted as people see them, so a name that
 * starts with an accent or an emoji keeps it whole.
 */
export function initialsOf(name: string): string {
  const words = name
    .trim()
    .split(/\s+/u)
    .filter((word) => word.length > 0);
  if (words.length === 0) {
    return "?";
  }
  const first = Array.from(words[0])[0];
  if (words.length === 1) {
    return first.toLocaleUpperCase();
  }
  const last = Array.from(words[words.length - 1])[0];
  return `${first}${last}`.toLocaleUpperCase();
}
