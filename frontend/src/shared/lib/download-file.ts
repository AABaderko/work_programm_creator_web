/** MIME-тип, который браузеры не пытаются открыть во встроенном просмотрщике. */
const DOWNLOAD_MIME_TYPE = 'application/octet-stream'

/**
 * Задержка перед освобождением blob-URL. Yandex Browser и некоторые другие
 * браузеры начинают скачивание асинхронно; при раннем revoke ссылка ломается
 * и вкладка открывает пустой blob:URL.
 */
const REVOKE_DELAY_MS = 40_000

/** Сохраняет уже полученные байты в файл через браузер. */
export function downloadBlob(content: Blob, fileName: string): void {
  // Офисные MIME-типы (DOCX, XLSX и т. п.) Yandex Browser может открыть в
  // собственном просмотрщике, игнорируя атрибут download. Нейтральный
  // application/octet-stream заставляет браузер скачать файл.
  const downloadContent =
    content.type === DOWNLOAD_MIME_TYPE
      ? content
      : new Blob([content], { type: DOWNLOAD_MIME_TYPE })

  const url = URL.createObjectURL(downloadContent)
  const link = document.createElement('a')
  link.href = url
  link.download = fileName
  link.rel = 'noopener'
  link.style.display = 'none'
  document.body.appendChild(link)
  link.click()
  // Ссылку и blob-URL убираем с запасом: синхронное удаление после click
  // часть браузеров воспринимает как отмену скачивания.
  setTimeout(() => {
    link.remove()
    URL.revokeObjectURL(url)
  }, REVOKE_DELAY_MS)
}
