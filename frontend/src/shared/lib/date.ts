/** Форматы дат в интерфейсе: дата `dd.mm.yyyy`, дата и время `hh:mm dd.mm.yyyy`. */

const dateTimeFormatter = new Intl.DateTimeFormat('ru-RU', {
  day: '2-digit',
  month: '2-digit',
  year: 'numeric',
  hour: '2-digit',
  minute: '2-digit',
  hour12: false,
  timeZone: 'UTC',
})

/** Дата без времени из ISO-строки API. */
export function formatDate(value: string | null | undefined): string {
  if (!value) return '—'
  const match = /^(\d{4})-(\d{2})-(\d{2})/.exec(value)
  const [, year, month, day] = match ?? []
  if (!year || !month || !day) return '—'
  return `${day}.${month}.${year}`
}

/** Дата и время из ISO-строки API. */
export function formatDateTime(value: string | null | undefined): string {
  if (!value) return '—'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return '—'

  const parts = dateTimeFormatter.formatToParts(date)
  const part = (type: Intl.DateTimeFormatPartTypes): string =>
    parts.find((item) => item.type === type)?.value ?? ''
  const time = `${part('hour')}:${part('minute')}`
  const day = `${part('day')}.${part('month')}.${part('year')}`
  return `${time} ${day}`
}
