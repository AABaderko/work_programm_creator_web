import { Navigate, createBrowserRouter } from 'react-router-dom'
import { AppLayout } from '@/app/layouts/app-layout'
import { ProtectedRoute } from '@/features/auth/protected-route'
import LoginPage from '@/pages/login-page'
import NotFoundPage from '@/pages/not-found-page'
import UsersPage from '@/pages/users-page'

export const router = createBrowserRouter([
  { path: '/', element: <Navigate to="/users" replace /> },
  { path: '/login', element: <LoginPage /> },
  {
    element: (
      <ProtectedRoute>
        <AppLayout />
      </ProtectedRoute>
    ),
    children: [{ path: '/users', element: <UsersPage /> }],
  },
  { path: '*', element: <NotFoundPage /> },
])
