import { useState } from 'react'
import { toast } from 'sonner'
import { getErrorMessage } from '@/api/errors'
import { useCreateFeedbackMutation } from '@/entities/feedback/hooks'
import type { FeedbackFormValues } from '@/entities/feedback/schema'
import { clearPageError } from '@/shared/lib/page-error'
import { Tabs } from '@/shared/ui/tabs'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/shared/ui/dialog'
import { FeedbackForm } from './feedback-form'
import { buildFeedbackDefaults } from './lib/feedback-context'
import { MyFeedbackList } from './my-feedback-list'

interface FeedbackDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
}

function FeedbackDialogContent({ onClose }: { onClose: () => void }): JSX.Element {
  const createMutation = useCreateFeedbackMutation()
  // Форма монтируется при каждом открытии: страница и ошибка подставляются заново.
  const [defaults] = useState(() => buildFeedbackDefaults())

  const handleSubmit = async (values: FeedbackFormValues): Promise<void> => {
    try {
      await createMutation.mutateAsync(values)
      toast.success('Обращение отправлено')
      clearPageError()
      onClose()
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось отправить обращение'))
    }
  }

  return (
    <DialogContent className="max-h-[90vh] overflow-y-auto sm:max-w-2xl">
      <DialogHeader>
        <DialogTitle>Обратная связь</DialogTitle>
        <DialogDescription>
          Отправьте вопрос, ошибку или предложение. Отвечают только администраторы — ответ появится
          в «Моих обращениях» и в уведомлении.
        </DialogDescription>
      </DialogHeader>
      <Tabs
        ariaLabel="Обратная связь"
        tabs={[
          {
            id: 'new',
            label: 'Новое обращение',
            content: (
              <FeedbackForm
                defaultValues={defaults}
                isSubmitting={createMutation.isPending}
                submitLabel="Отправить"
                onCancel={onClose}
                onSubmit={handleSubmit}
              />
            ),
          },
          {
            id: 'mine',
            label: 'Мои обращения',
            content: <MyFeedbackList />,
          },
        ]}
      />
    </DialogContent>
  )
}

/** Диалог обратной связи: новое обращение и ответы администратора. */
export function FeedbackDialog({ open, onOpenChange }: FeedbackDialogProps): JSX.Element {
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      {open ? <FeedbackDialogContent onClose={() => onOpenChange(false)} /> : null}
    </Dialog>
  )
}
