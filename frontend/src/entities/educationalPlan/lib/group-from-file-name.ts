/** Номер группы из имени файла — то же правило, что используется при импорте на бэкенде. */
const GROUP_PATTERN = /группа\s*([^_\\/]+?)(?:_|\.|$)/i

export function groupFromFileName(fileName: string): string {
  return GROUP_PATTERN.exec(fileName)?.[1]?.trim() ?? ''
}
