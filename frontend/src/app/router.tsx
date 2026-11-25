import { Navigate, createBrowserRouter } from 'react-router-dom'
import { AppLayout } from '@/app/layouts/app-layout'
import { ProtectedRoute } from '@/features/auth/protected-route'
import { RequirePermission } from '@/features/auth/require-permission'
import BaseSectionsPage from '@/pages/base-sections-page'
import CmksPage from '@/pages/cmks-page'
import DepartmentsPage from '@/pages/departments-page'
import EducationalPlanDetailPage from '@/pages/educational-plan-detail-page'
import EducationalPlansPage from '@/pages/educational-plans-page'
import HomePage from '@/pages/home-page'
import LoginPage from '@/pages/login-page'
import NotFoundPage from '@/pages/not-found-page'
import PositionsPage from '@/pages/positions-page'
import SpecialtyDepartmentsPage from '@/pages/specialty-departments-page'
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
      {
        path: '/specialty-departments',
        element: (
          <RequirePermission permission="directories:read">
            <SpecialtyDepartmentsPage />
          </RequirePermission>
        ),
      },
      {
        path: '/educational-plans',
        element: (
          <RequirePermission permission="plans:read">
            <EducationalPlansPage />
          </RequirePermission>
        ),
      },
      {
        path: '/educational-plans/:planId',
        element: (
          <RequirePermission permission="plans:read">
            <EducationalPlanDetailPage />
          </RequirePermission>
        ),
      },
      {
        path: '/base-sections',
        element: (
          <RequirePermission permission="plans:manage">
            <BaseSectionsPage />
          </RequirePermission>
        ),
      },
    ],
  },
  { path: '*', element: <NotFoundPage /> },
])
