// Pure helpers shared by `SlashMenu` and tests. Kept in a separate file so
// SlashMenu only exports a component (react-refresh friendliness).

export function moveActive(items: number, current: number, dir: 1 | -1): number {
  if (items === 0) return 0;
  return (current + dir + items) % items;
}
