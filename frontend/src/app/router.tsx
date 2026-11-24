import { Navigate, createBrowserRouter } from 'react-router-dom'
import { AppLayout } from '@/app/layouts/app-layout'
import { ProtectedRoute } from '@/features/auth/protected-route'
import { RequirePermission } from '@/features/auth/require-permission'
import CmksPage from '@/pages/cmks-page'
import DepartmentsPage from '@/pages/departments-page'
import HomePage from '@/pages/home-page'
import LoginPage from '@/pages/login-page'
import NotFoundPage from '@/pages/not-found-page'
import PositionsPage from '@/pages/positions-page'
import UsersPage from '@/pages/users-page'

export const router = createBrowserRouter([
  { path: '/', element: <Navigate to="/home" replace /> },
  { path: '/login', element: <LoginPage /> },
  {
    element: (
      <ProtectedRoute>
        <AppLayout />
      </ProtectedRoute>
    ),
    children: [
      { path: '/home', element: <HomePage /> },
      {
        path: '/users',
        element: (
          <RequirePermission permission="users:read">
            <UsersPage />
          </RequirePermission>
        ),
      },
      {
        path: '/positions',
        element: (
          <RequirePermission permission="directories:read">
            <PositionsPage />
          </RequirePermission>
        ),
      },
      {
        path: '/departments',
        element: (
          <RequirePermission permission="directories:read">
            <DepartmentsPage />
          </RequirePermission>
        ),
      },
      {
        path: '/cmks',
        element: (
          <RequirePermission permission="directories:read">
            <CmksPage />
          </RequirePermission>
        ),
      },
    ],
  },
  { path: '*', element: <NotFoundPage /> },
])
