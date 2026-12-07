/** Человекочитаемая подпись вида программы СПО. */
export function programKindLabel(kind: string): string {
  if (kind === 'профессия') return 'Профессия'
  if (kind === 'специальность') return 'Специальность'
  return kind
}
