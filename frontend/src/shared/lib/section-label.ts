/** Подпись раздела: сокращённый индекс перед полным наименованием. */
export function sectionLabel(code: string, name: string): string {
  const index = code.trim()
  const title = name.trim()
  if (index === '') return title
  return title === '' ? index : `${index} ${title}`
}
