/** Тип источника справочника изданий. */
export type PublicationKind = 'book' | 'article' | 'electronic' | 'normative'

/** Язык/происхождение источника (влияет на раздел списка литературы). */
export type PublicationLanguage = 'ru' | 'foreign'

/** Источник справочника печатных и электронных изданий. */
export interface Publication {
  id: string
  kind: PublicationKind
  language: PublicationLanguage
  title: string
  authors: string
  title_info: string
  responsibility: string
  edition_info: string
  place: string
  publisher: string
  year: number | null
  pages: string
  physical_info: string
  series: string
  series_issn: string
  notes: string
  isbn: string
  container_title: string
  issue: string
  url: string
  created_by_id: string | null
  created_at: string
  updated_at: string
  /** Готовая библиографическая ссылка по ГОСТ Р 7.0.100-2018. */
  reference: string
}

export interface PublicationListResponse {
  items: Publication[]
  total: number
}

export interface PublicationQuery {
  search?: string
  skip?: number
  limit?: number
}

export interface CreatePublicationRequest {
  kind: PublicationKind
  language: PublicationLanguage
  title: string
  authors: string
  title_info: string
  responsibility: string
  edition_info: string
  place: string
  publisher: string
  year: number | null
  pages: string
  physical_info: string
  series: string
  series_issn: string
  notes: string
  isbn: string
  container_title: string
  issue: string
  url: string
  access_date: string | null
}

export type UpdatePublicationRequest = Partial<CreatePublicationRequest>

/** Подписи типов источников для интерфейса. */
export const PUBLICATION_KIND_LABELS: Record<PublicationKind, string> = {
  book: 'Книга (печатная)',
  article: 'Статья',
  electronic: 'Электронный ресурс',
  normative: 'Нормативный документ',
}

export const PUBLICATION_LANGUAGE_LABELS: Record<PublicationLanguage, string> = {
  ru: 'Отечественный',
  foreign: 'Зарубежный',
}
