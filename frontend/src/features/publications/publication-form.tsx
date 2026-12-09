import { zodResolver } from '@hookform/resolvers/zod'
import { Controller, useForm, type UseFormRegisterReturn } from 'react-hook-form'
import { publicationFormSchema, type PublicationFormValues } from '@/entities/publication/schema'
import type { Publication } from '@/entities/publication/types'
import { Button } from '@/shared/ui/button'
import { FormError } from '@/shared/ui/form-error'
import { Input } from '@/shared/ui/input'
import { Label } from '@/shared/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/shared/ui/select'

export function publicationToFormValues(publication: Publication): PublicationFormValues {
  return {
    kind: publication.kind,
    language: publication.language,
    title: publication.title,
    authors: publication.authors,
    title_info: publication.title_info,
    responsibility: publication.responsibility,
    edition_info: publication.edition_info,
    place: publication.place,
    publisher: publication.publisher,
    year: publication.year ? String(publication.year) : '',
    pages: publication.pages,
    physical_info: publication.physical_info,
    series: publication.series,
    series_issn: publication.series_issn,
    notes: publication.notes,
    isbn: publication.isbn,
    container_title: publication.container_title,
    issue: publication.issue,
    url: publication.url,
  }
}

export const EMPTY_PUBLICATION_VALUES: PublicationFormValues = {
  kind: 'book',
  language: 'ru',
  title: '',
  authors: '',
  title_info: '',
  responsibility: '',
  edition_info: '',
  place: '',
  publisher: '',
  year: '',
  pages: '',
  physical_info: '',
  series: '',
  series_issn: '',
  notes: '',
  isbn: '',
  container_title: '',
  issue: '',
  url: '',
}

interface PublicationFormProps {
  defaultValues: PublicationFormValues
  isSubmitting: boolean
  submitLabel: string
  onCancel: () => void
  onSubmit: (values: PublicationFormValues) => Promise<void>
}

function Field({
  id,
  label,
  error,
  placeholder,
  register,
  type = 'text',
}: {
  id: string
  label: string
  error?: string
  placeholder?: string
  register: UseFormRegisterReturn
  type?: string
}): JSX.Element {
  return (
    <div className="space-y-2">
      <Label htmlFor={id}>{label}</Label>
      <Input id={id} type={type} placeholder={placeholder} {...register} />
      <FormError message={error} />
    </div>
  )
}

/** Форма источника: области описания по ГОСТ Р 7.0.100-2018. */
export function PublicationForm({
  defaultValues,
  isSubmitting,
  submitLabel,
  onCancel,
  onSubmit,
}: PublicationFormProps): JSX.Element {
  const form = useForm<PublicationFormValues>({
    resolver: zodResolver(publicationFormSchema),
    defaultValues,
  })
  const errors = form.formState.errors
  const kind = form.watch('kind')
  const isArticle = kind === 'article'
  const isElectronic = kind === 'electronic'

  return (
    <form className="space-y-4" onSubmit={form.handleSubmit(onSubmit)} noValidate>
      <div className="grid gap-4 sm:grid-cols-2">
        <div className="space-y-2">
          <Label htmlFor="publication-kind">Тип источника</Label>
          <Controller
            control={form.control}
            name="kind"
            render={({ field }) => (
              <Select value={field.value} onValueChange={field.onChange}>
                <SelectTrigger id="publication-kind">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="book">Книга (печатная)</SelectItem>
                  <SelectItem value="article">Статья</SelectItem>
                  <SelectItem value="electronic">Электронный ресурс</SelectItem>
                  <SelectItem value="normative">Нормативный документ</SelectItem>
                </SelectContent>
              </Select>
            )}
          />
        </div>
        {!isArticle && !isElectronic ? (
          <div className="space-y-2">
            <Label htmlFor="publication-language">Происхождение</Label>
            <Controller
              control={form.control}
              name="language"
              render={({ field }) => (
                <Select value={field.value} onValueChange={field.onChange}>
                  <SelectTrigger id="publication-language">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="ru">Отечественный</SelectItem>
                    <SelectItem value="foreign">Зарубежный</SelectItem>
                  </SelectContent>
                </Select>
              )}
            />
          </div>
        ) : null}
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <Field
          id="publication-authors"
          label="Авторы"
          placeholder="Иванов И. И., Петров П. П."
          error={errors.authors?.message}
          register={form.register('authors')}
        />
        <Field
          id="publication-title"
          label="Заглавие"
          placeholder={isArticle ? 'Название статьи' : 'Название книги'}
          error={errors.title?.message}
          register={form.register('title')}
        />
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <Field
          id="publication-title-info"
          label="Сведения, относящиеся к заглавию"
          placeholder={isArticle ? 'сборник статей' : 'учебник'}
          error={errors.title_info?.message}
          register={form.register('title_info')}
        />
        <Field
          id="publication-responsibility"
          label="Сведения об ответственности"
          placeholder="под ред. Иванова И. И."
          error={errors.responsibility?.message}
          register={form.register('responsibility')}
        />
      </div>

      {isArticle ? (
        <div className="grid gap-4 sm:grid-cols-2">
          <Field
            id="publication-container"
            label="Название журнала / сборника"
            placeholder="Среднее профессиональное образование"
            error={errors.container_title?.message}
            register={form.register('container_title')}
          />
          <Field
            id="publication-issue"
            label="Номер / выпуск"
            placeholder="3"
            error={errors.issue?.message}
            register={form.register('issue')}
          />
        </div>
      ) : (
        <>
          <div className="grid gap-4 sm:grid-cols-2">
            <Field
              id="publication-edition-info"
              label="Сведения об издании"
              placeholder="2-е изд., перераб. и доп."
              error={errors.edition_info?.message}
              register={form.register('edition_info')}
            />
            <Field
              id="publication-year"
              label="Год издания"
              placeholder="2020"
              error={errors.year?.message}
              register={form.register('year')}
            />
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <Field
              id="publication-place"
              label="Место публикации"
              placeholder="Москва"
              error={errors.place?.message}
              register={form.register('place')}
            />
            <Field
              id="publication-publisher"
              label="Издательство"
              placeholder="Наука"
              error={errors.publisher?.message}
              register={form.register('publisher')}
            />
          </div>
        </>
      )}

      <div className="grid gap-4 sm:grid-cols-2">
        <Field
          id="publication-pages"
          label={isArticle ? 'Страницы статьи' : 'Объём (число страниц)'}
          placeholder={isArticle ? '64–77' : '400'}
          error={errors.pages?.message}
          register={form.register('pages')}
        />
        <Field
          id="publication-physical-info"
          label="Физическая характеристика"
          placeholder="ил."
          error={errors.physical_info?.message}
          register={form.register('physical_info')}
        />
      </div>

      {!isArticle ? (
        <div className="grid gap-4 sm:grid-cols-2">
          <Field
            id="publication-series"
            label="Серия"
            placeholder="Среднее профессиональное образование"
            error={errors.series?.message}
            register={form.register('series')}
          />
          <Field
            id="publication-series-issn"
            label="ISSN серии"
            placeholder="1234-5678"
            error={errors.series_issn?.message}
            register={form.register('series_issn')}
          />
        </div>
      ) : null}

      <div className="grid gap-4 sm:grid-cols-2">
        <Field
          id="publication-isbn"
          label={isArticle ? 'ISSN' : 'ISBN'}
          placeholder={isArticle ? '0321-2345' : '978-5-02-000000-0'}
          error={errors.isbn?.message}
          register={form.register('isbn')}
        />
        <Field
          id="publication-notes"
          label="Примечания"
          placeholder="Библиогр.: с. 396–398"
          error={errors.notes?.message}
          register={form.register('notes')}
        />
      </div>

      {isElectronic ? (
        <div className="grid gap-4 sm:grid-cols-2">
          <Field
            id="publication-url"
            label="URL"
            type="url"
            placeholder="https://portal.example.com/source"
            error={errors.url?.message}
            register={form.register('url')}
          />
        </div>
      ) : null}

      <div className="flex justify-end gap-2 pt-2">
        <Button type="button" variant="outline" onClick={onCancel} disabled={isSubmitting}>
          Отмена
        </Button>
        <Button type="submit" disabled={isSubmitting}>
          {isSubmitting ? 'Сохранение...' : submitLabel}
        </Button>
      </div>
    </form>
  )
}
