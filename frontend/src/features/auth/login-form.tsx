import { zodResolver } from '@hookform/resolvers/zod'
import { useForm } from 'react-hook-form'
import { useNavigate } from 'react-router-dom'
import { toast } from 'sonner'
import { z } from 'zod'
import { getErrorMessage } from '@/api/errors'
import { useLoginMutation } from '@/entities/session/hooks'
import { Button } from '@/shared/ui/button'
import { FormError } from '@/shared/ui/form-error'
import { Input } from '@/shared/ui/input'
import { Label } from '@/shared/ui/label'

const loginFormSchema = z.object({
  login: z.string().min(1, 'Введите логин'),
  password: z.string().min(1, 'Введите пароль'),
})

type LoginFormValues = z.infer<typeof loginFormSchema>

export function LoginForm(): JSX.Element {
  const navigate = useNavigate()
  const loginMutation = useLoginMutation()
  const form = useForm<LoginFormValues>({
    resolver: zodResolver(loginFormSchema),
    defaultValues: { login: '', password: '' },
  })

  const onSubmit = form.handleSubmit(async (values) => {
    try {
      await loginMutation.mutateAsync(values)
      toast.success('Вы вошли в систему')
      navigate('/home', { replace: true })
    } catch (error) {
      toast.error(getErrorMessage(error, 'Не удалось войти'))
    }
  })

  return (
    <form className="space-y-4" onSubmit={onSubmit} noValidate>
      <div className="space-y-2">
        <Label htmlFor="login">Логин</Label>
        <Input
          id="login"
          autoComplete="username"
          placeholder="Введите логин"
          aria-invalid={Boolean(form.formState.errors.login)}
          {...form.register('login')}
        />
        <FormError message={form.formState.errors.login?.message} />
      </div>

      <div className="space-y-2">
        <Label htmlFor="password">Пароль</Label>
        <Input
          id="password"
          type="password"
          autoComplete="current-password"
          placeholder="Введите пароль"
          aria-invalid={Boolean(form.formState.errors.password)}
          {...form.register('password')}
        />
        <FormError message={form.formState.errors.password?.message} />
      </div>

      <Button className="w-full" type="submit" disabled={form.formState.isSubmitting}>
        {form.formState.isSubmitting ? 'Вход...' : 'Войти'}
      </Button>
    </form>
  )
}
