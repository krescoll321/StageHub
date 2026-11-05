/* Stage Hub Permissions */

export const permissions = [
  'dashboard.view',
  'schedule.view',
  'schedule.edit',
  'roster.view',
  'roster.edit',
  'attendance.view',
  'attendance.edit',
  'reports.view',
  'reports.create',
  'users.manage'
] as const

export type Permission = typeof permissions[number]

/* User Roles */

export type UserRole =
  | 'Administrator'
  | 'Stage Manager'
  | 'Performer'
  | 'Designer'

/* Default Role Permissions */

export const rolePermissions: Record<UserRole, Permission[]> = {
  Administrator: [...permissions],

  'Stage Manager': [
    'dashboard.view',
    'schedule.view',
    'schedule.edit',
    'roster.view',
    'attendance.view',
    'attendance.edit',
    'reports.view',
    'reports.create'
  ],

  Performer: [
    'dashboard.view',
    'schedule.view',
    'roster.view'
  ],

  Designer: [
    'dashboard.view',
    'schedule.view',
    'roster.view',
    'reports.view'
  ]
}

/* User Account */

export type StageHubUser = {
  id: string
  name: string
  email: string
  role: UserRole
  permissions: Permission[]
}
