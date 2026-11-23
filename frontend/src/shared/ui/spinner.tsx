export function Spinner({ label = 'Загрузка...' }: { label?: string }): JSX.Element {
  return (
    <div
      className="flex min-h-[200px] w-full items-center justify-center text-sm text-muted-foreground"
      role="status"
    >
      <span className="h-5 w-5 animate-spin rounded-full border-2 border-muted border-t-primary" />
      <span className="ml-3">{label}</span>
    </div>
  )
}
