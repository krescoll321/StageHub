import { useState } from 'react'
import {
  permissions,
  rolePermissions,
  type Permission,
  type StageHubUser,
  type UserRole
} from '../types/permissions'
import AddUserForm, {
  type NewUser
} from '../components/AddUserForm'
import RemoveUserModal from '../components/RemoveUserModal'
import PendingRegistrations from '../components/PendingRegistrations'
import '../styles/UserManagement.css'

type UserManagementPageProps = {
  users: StageHubUser[]
  onUsersChange: (users: StageHubUser[]) => void
  onCreateUser: (user: NewUser) => Promise<boolean>
  onRemoveUser: (userId: string) => Promise<boolean>
  currentUserId: string
  canCreateUsers: boolean
  canRemoveUsers: boolean
  onRegistrationApproved: () => Promise<void>
}

const roles: UserRole[] = [
  'Administrator',
  'Stage Manager',
  'Performer',
  'Designer'
]

const permissionLabels: Record<Permission, string> = {
  'dashboard.view': 'View Dashboard',
  'schedule.view': 'View Schedule',
  'schedule.edit': 'Manage Schedule',
  'roster.view': 'View Roster',
  'roster.edit': 'Manage Roster',
  'attendance.view': 'View Attendance',
  'attendance.edit': 'Manage Attendance',
  'reports.view': 'View Reports',
  'reports.create': 'Create Reports',
  'users.manage': 'Manage Users'
}

function UserManagementPage({
  users,
  onUsersChange,
  onCreateUser,
  onRemoveUser,
  currentUserId,
  canCreateUsers,
  canRemoveUsers,
  onRegistrationApproved
}: UserManagementPageProps) {
  const [activeTab, setActiveTab] = useState<'users' | 'pending'>('users')
  const [showAddUser, setShowAddUser] = useState(false)

  const [userToRemove, setUserToRemove] =
    useState<StageHubUser | null>(null)

  const [selectedUserId, setSelectedUserId] =
    useState<string | null>(null)

  const [search, setSearch] = useState('')

  const selectedUser = users.find(
    user => user.id === selectedUserId
  )

  const filteredUsers = users.filter(user => {
    const query = search.trim().toLowerCase()

    return (
      user.name.toLowerCase().includes(query) ||
      user.email.toLowerCase().includes(query) ||
      user.role.toLowerCase().includes(query)
    )
  })

  const administratorCount = users.filter(
    user => user.role === 'Administrator'
  ).length

  const performerCount = users.filter(
    user => user.role === 'Performer'
  ).length

  function updateUser(
    userId: string,
    changes: Partial<StageHubUser>
  ) {
    const updatedUsers = users.map(user =>
      user.id === userId
        ? { ...user, ...changes }
        : user
    )

    onUsersChange(updatedUsers)
  }

  function changeRole(userId: string, role: UserRole) {
    const user = users.find(account => account.id === userId)

    if (!user) return

    const remainingAdministrators = users.filter(
      account => account.role === 'Administrator'
    ).length

    if (
      user.role === 'Administrator' &&
      role !== 'Administrator' &&
      remainingAdministrators <= 1
    ) {
      alert('At least one administrator must remain.')
      return
    }

    updateUser(userId, {
      role,
      permissions: [...rolePermissions[role]]
    })
  }

  function togglePermission(
    userId: string,
    permission: Permission
  ) {
    const user = users.find(account => account.id === userId)

    if (!user) return

    if (
      user.role === 'Administrator' &&
      permission === 'users.manage' &&
      user.permissions.includes(permission)
    ) {
      const otherAdministratorsWithAccess = users.some(
        account =>
          account.id !== userId &&
          account.role === 'Administrator' &&
          account.permissions.includes('users.manage')
      )

      if (!otherAdministratorsWithAccess) {
        alert(
          'At least one administrator must retain user management access.'
        )
        return
      }
    }

    const updatedPermissions = user.permissions.includes(permission)
      ? user.permissions.filter(item => item !== permission)
      : [...user.permissions, permission]

    updateUser(userId, {
      permissions: updatedPermissions
    })
  }

  function resetPermissions(userId: string) {
    const user = users.find(account => account.id === userId)

    if (!user) return

    updateUser(userId, {
      permissions: [...rolePermissions[user.role]]
    })
  }

  async function handleRemoveUser() {
    if (!userToRemove || !canRemoveUsers) return

    if (userToRemove.id === currentUserId) return

    const success = await onRemoveUser(userToRemove.id)

    if (success) {
      setSelectedUserId(null)
      setUserToRemove(null)
    }
  }

  return (
    <div className="user-management-page">
      {userToRemove && canRemoveUsers && (
        <RemoveUserModal
          user={userToRemove}
          onConfirm={handleRemoveUser}
          onCancel={() => setUserToRemove(null)}
        />
      )}

      <div className="page-header user-management-header">
        <div>
          <h1>User Management</h1>
          <p>
            Manage Stage Hub accounts, roles, and access permissions.
          </p>
        </div>

        {canCreateUsers && (
          <button
            type="button"
            className="add-user-button"
            onClick={() => setShowAddUser(true)}
            disabled={showAddUser || userToRemove !== null}
          >
            + Add User
          </button>
        )}
      </div>

      {canCreateUsers && showAddUser && (
        <AddUserForm
          onCreate={onCreateUser}
          onCancel={() => setShowAddUser(false)}
        />
      )}

      <div className="user-management-stats">
        <div className="user-management-stat">
          <span>Total Users</span>
          <strong>{users.length}</strong>
        </div>

        <div className="user-management-stat">
          <span>Administrators</span>
          <strong>{administratorCount}</strong>
        </div>

        <div className="user-management-stat">
          <span>Performers</span>
          <strong>{performerCount}</strong>
        </div>
      </div>

      {canCreateUsers && (
        <div className="user-management-tabs">
          <button
            type="button"
            className={`user-management-tab${activeTab === 'users' ? ' active' : ''}`}
            aria-pressed={activeTab === 'users'}
            onClick={() => setActiveTab('users')}
          >
            Active Users
          </button>
          <button
            type="button"
            className={`user-management-tab${activeTab === 'pending' ? ' active' : ''}`}
            aria-pressed={activeTab === 'pending'}
            onClick={() => setActiveTab('pending')}
          >
            Pending Registrations
          </button>
        </div>
      )}

      {canCreateUsers && activeTab === 'pending' && (
        <PendingRegistrations onApproved={onRegistrationApproved} />
      )}

      <div
        className="user-management-layout"
        style={canCreateUsers && activeTab === 'pending' ? { display: 'none' } : undefined}
      >
        <section className="user-management-panel">
          <div className="user-management-panel-heading">
            <div>
              <h2>User Accounts</h2>
              <p>Select an account to manage its permissions.</p>
            </div>

            <span className="user-management-count">
              {users.length} users
            </span>
          </div>

          <div className="user-management-search">
            <label htmlFor="user-search">Search Users</label>

            <input
              id="user-search"
              type="search"
              placeholder="Search by name, email, or role..."
              value={search}
              onChange={event => setSearch(event.target.value)}
            />
          </div>

          <div className="user-management-user-list">
            {filteredUsers.length === 0 ? (
              <div className="user-management-empty">
                No users match your search.
              </div>
            ) : (
              filteredUsers.map(user => (
                <button
                  type="button"
                  key={user.id}
                  className={
                    selectedUserId === user.id
                      ? 'user-management-user selected'
                      : 'user-management-user'
                  }
                  onClick={() => setSelectedUserId(user.id)}
                >
                  <span className="user-management-avatar">
                    {user.name.charAt(0).toUpperCase()}
                  </span>

                  <span className="user-management-user-info">
                    <strong>{user.name}</strong>
                    <small>{user.email}</small>

                    <span className="user-management-role">
                      {user.role}
                    </span>
                  </span>

                  <span className="user-management-chevron">
                    ›
                  </span>
                </button>
              ))
            )}
          </div>
        </section>

        <section className="user-management-panel">
          {!selectedUser ? (
            <div className="user-management-placeholder">
              <div className="user-management-placeholder-icon">
                <span>⚙</span>
              </div>

              <h2>Account Settings</h2>

              <p>
                Select a user from the list to edit their role
                and individual permissions.
              </p>
            </div>
          ) : (
            <>
              <div className="user-management-panel-heading">
                <div>
                  <h2>Account Settings</h2>
                  <p>Manage this user's Stage Hub access.</p>
                </div>
              </div>

              <div className="user-management-selected-user">
                <span className="user-management-avatar large">
                  {selectedUser.name.charAt(0).toUpperCase()}
                </span>

                <div>
                  <h3>{selectedUser.name}</h3>
                  <p>{selectedUser.email}</p>

                  <span className="user-management-role">
                    {selectedUser.role}
                  </span>
                </div>
              </div>

              <div className="user-management-role-field">
                <label htmlFor="user-role">
                  Assigned Role
                </label>

                <select
                  id="user-role"
                  value={selectedUser.role}
                  onChange={event =>
                    changeRole(
                      selectedUser.id,
                      event.target.value as UserRole
                    )
                  }
                >
                  {roles.map(role => (
                    <option key={role} value={role}>
                      {role}
                    </option>
                  ))}
                </select>

                <p>
                  Changing a role applies its default permissions.
                  You can customize them below.
                </p>
              </div>

              <div className="user-management-permissions-heading">
                <div>
                  <h3>Individual Permissions</h3>

                  <p>
                    Choose which features this account can access.
                  </p>
                </div>

                <button
                  type="button"
                  className="user-management-reset-button"
                  onClick={() => resetPermissions(selectedUser.id)}
                >
                  Reset Defaults
                </button>
              </div>

              <div className="user-management-permission-list">
                {permissions.map(permission => (
                  <label
                    key={permission}
                    className="user-management-permission"
                  >
                    <span className="user-management-permission-info">
                      <strong>
                        {permissionLabels[permission]}
                      </strong>

                      <small>{permission}</small>
                    </span>

                    <input
                      type="checkbox"
                      checked={selectedUser.permissions.includes(
                        permission
                      )}
                      onChange={() =>
                        togglePermission(
                          selectedUser.id,
                          permission
                        )
                      }
                    />
                  </label>
                ))}
              </div>

              <div className="user-management-save-note">
                <span>✓</span>
                Changes are saved automatically.
              </div>

              {canRemoveUsers &&
                selectedUser.id !== currentUserId && (
                  <div className="user-management-danger-zone">
                    <div>
                      <h3>Remove Account</h3>
                      <p>
                        Revoke this user's access to Stage Hub.
                      </p>
                    </div>

                    <button
                      type="button"
                      className="remove-user-button"
                      onClick={() => setUserToRemove(selectedUser)}
                      disabled={
                        showAddUser || userToRemove !== null
                      }
                    >
                      Remove User
                    </button>
                  </div>
                )}
            </>
          )}
        </section>
      </div>
    </div>
  )
}

export default UserManagementPage