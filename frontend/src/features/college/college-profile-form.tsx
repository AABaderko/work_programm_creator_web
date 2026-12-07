import { zodResolver } from '@hookform/resolvers/zod'
import { useForm } from 'react-hook-form'
import { toast } from 'sonner'
import { getErrorMessage } from '@/api/errors'
import { collegeProfileFormSchema, type CollegeProfileFormValues } from '@/entities/college/schema'
import { useUpdateCollegeProfileMutation } from '@/entities/college/hooks'
import type { CollegeProfile } from '@/entities/college/types'
import { Button } from '@/shared/ui/button'
import { FormError } from '@/shared/ui/form-error'
import { Input } from '@/shared/ui/input'
import { Label } from '@/shared/ui/label'

interface CollegeProfileFormProps {
  profile: CollegeProfile
  canManage: boolean
}

/** Форма реквизитов организации: министерство, полное и краткое наименование. */
export function CollegeProfileForm({ profile, canManage }: CollegeProfileFormProps): JSX.Element {
  const updateMutation = useUpdateCollegeProfileMutation()
  const form = useForm<CollegeProfileFormValues>({
    resolver: zodResolver(collegeProfileFormSchema),
    defaultValues: {
      ministry_name: profile.ministry_name,
      organization_name: profile.organization_name,
      organization_short_name: profile.organization_short_name,
    },
  })
  const errors = form.formState.errors

  const handleSubmit = async (values: CollegeProfileFormValues): Promise<void> => {
    try {
      await updateMutation.mutateAsync(values)
      toast.success('Реквизиты колледжа сохранены')
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось сохранить реквизиты колледжа'))
    }
  }

  return (
    <form
      className="space-y-4"
      onSubmit={form.handleSubmit((values) => void handleSubmit(values))}
      noValidate
    >
      <div className="space-y-2">
        <Label htmlFor="college-ministry">Министерство</Label>
        <Input
          id="college-ministry"
          placeholder="Министерство образования Кузбасса"
          disabled={!canManage}
          {...form.register('ministry_name')}
        />
        <FormError message={errors.ministry_name?.message} />
      </div>

      <div className="space-y-2">
        <Label htmlFor="college-organization-name">Наименование организации</Label>
        <Input
          id="college-organization-name"
          placeholder="Государственное профессиональное образовательное учреждение ..."
          disabled={!canManage}
          {...form.register('organization_name')}
        />
        <FormError message={errors.organization_name?.message} />
      </div>

      <div className="space-y-2">
        <Label htmlFor="college-short-name">Краткое наименование</Label>
        <Input
          id="college-short-name"
          placeholder="ГПОУ ..."
          disabled={!canManage}
          {...form.register('organization_short_name')}
        />
        <FormError message={errors.organization_short_name?.message} />
      </div>

      {canManage ? (
        <div className="flex justify-end">
          <Button type="submit" disabled={updateMutation.isPending}>
            {updateMutation.isPending ? 'Сохранение...' : 'Сохранить'}
          </Button>
        </div>
      ) : null}
    </form>
  )
}
