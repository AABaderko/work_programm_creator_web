import { Navigate, createBrowserRouter } from 'react-router-dom'
import { AppLayout } from '@/app/layouts/app-layout'
import { ProtectedRoute } from '@/features/auth/protected-route'
import { RequirePermission } from '@/features/auth/require-permission'
import BaseSectionsPage from '@/pages/base-sections-page'
import CmksPage from '@/pages/cmks-page'
import DepartmentsPage from '@/pages/departments-page'
import EducationalPlanDetailPage from '@/pages/educational-plan-detail-page'
import EducationalPlansPage from '@/pages/educational-plans-page'
import FeedbackPage from '@/pages/feedback-page'
import HomePage from '@/pages/home-page'
import LoginPage from '@/pages/login-page'
import NotFoundPage from '@/pages/not-found-page'
import PositionsPage from '@/pages/positions-page'
import PublicationsPage from '@/pages/publications-page'
import SampleProgramsPage from '@/pages/sample-programs-page'
import SettingsPage from '@/pages/settings-page'
import SpecialtyDepartmentsPage from '@/pages/specialty-departments-page'
import TemplatesPage from '@/pages/templates-page'
import UsersPage from '@/pages/users-page'
import WorkProgramCreatePage from '@/pages/work-program-create-page'
import WorkProgramEditorPage from '@/pages/work-program-editor-page'
import CalendarPlansPage from '@/pages/calendar-plans-page'
import CalendarPlanDetailPage from '@/pages/calendar-plan-detail-page'
import CalendarPlanSettingsPage from '@/pages/calendar-plan-settings-page'
import WorkProgramSettingsPage from '@/pages/work-program-settings-page'
import WorkProgramsPage from '@/pages/work-programs-page'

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
      // Старые адреса настроек ведут на объединённую страницу «Настройки».
      { path: '/appearance', element: <Navigate to="/settings" replace /> },
      { path: '/college', element: <Navigate to="/settings" replace /> },
      {
        path: '/settings',
        element: <SettingsPage />,
      },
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
        path: '/work-programs',
        element: (
          <RequirePermission permission="plans:read">
            <WorkProgramsPage />
          </RequirePermission>
        ),
      },
      {
        path: '/work-programs/new',
        element: (
          <RequirePermission permission="plans:read">
            <WorkProgramCreatePage />
          </RequirePermission>
        ),
      },
      {
        path: '/work-programs/settings',
        element: (
          <RequirePermission permission="plans:manage">
            <WorkProgramSettingsPage />
          </RequirePermission>
        ),
      },
      {
        path: '/publications',
        element: (
          <RequirePermission permission="plans:read">
            <PublicationsPage />
          </RequirePermission>
        ),
      },
      {
        path: '/sample-programs',
        element: (
          <RequirePermission permission="plans:read">
            <SampleProgramsPage />
          </RequirePermission>
        ),
      },
      {
        path: '/templates',
        element: (
          <RequirePermission permission="plans:read">
            <TemplatesPage />
          </RequirePermission>
        ),
      },
      {
        path: '/calendar-plans',
        element: (
          <RequirePermission permission="plans:read">
            <CalendarPlansPage />
          </RequirePermission>
        ),
      },
      {
        path: '/calendar-plans/settings',
        element: (
          <RequirePermission permission="plans:manage">
            <CalendarPlanSettingsPage />
          </RequirePermission>
        ),
      },
      {
        path: '/calendar-plans/:calendarPlanId',
        element: (
          <RequirePermission permission="plans:read">
            <CalendarPlanDetailPage />
          </RequirePermission>
        ),
      },
      {
        path: '/work-programs/:workProgramId',
        element: (
          <RequirePermission permission="plans:read">
            <WorkProgramEditorPage />
          </RequirePermission>
        ),
      },
      {
        path: '/base-sections',
        element: (
          <RequirePermission permission="base_sections:manage">
            <BaseSectionsPage />
          </RequirePermission>
        ),
      },
      {
        path: '/feedback',
        element: (
          <RequirePermission permission="feedback:manage">
            <FeedbackPage />
          </RequirePermission>
        ),
      },
    ],
  },
  { path: '*', element: <NotFoundPage /> },
])
