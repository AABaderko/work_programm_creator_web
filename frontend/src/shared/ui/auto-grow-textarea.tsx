import { forwardRef, useEffect, useRef } from 'react'
import type { TextareaHTMLAttributes } from 'react'
import { cn } from '@/shared/lib/utils'
import { Textarea } from '@/shared/ui/textarea'
/** Многострочное поле, высота которого растёт вместе с текстом. */
export const AutoGrowTextarea = forwardRef<
  HTMLTextAreaElement,
  TextareaHTMLAttributes<HTMLTextAreaElement>
>(({ className, value, ...props }, ref) => {
  const innerRef = useRef<HTMLTextAreaElement | null>(null)
  const setRef = (element: HTMLTextAreaElement | null): void => {
    innerRef.current = element
    if (typeof ref === 'function') ref(element)
    else if (ref && typeof ref === 'object') ref.current = element
  }
  const text = typeof value === 'string' ? value : ''
  useEffect(() => {
    const element = innerRef.current
    if (element) {
      element.style.height = 'auto'
      element.style.height = `${element.scrollHeight}px`
    }
  }, [text])
  return (
    <Textarea
      ref={setRef}
      rows={1}
      className={cn('resize-none overflow-hidden', className)}
      value={value}
      {...props}
    />
  )
})
AutoGrowTextarea.displayName = 'AutoGrowTextarea'
