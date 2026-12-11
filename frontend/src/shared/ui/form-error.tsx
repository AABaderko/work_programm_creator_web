export function FormError({ message }: { message?: string | null }): JSX.Element | null {
  if (!message) return null
  return <p className="text-sm text-destructive">{message}</p>
}
