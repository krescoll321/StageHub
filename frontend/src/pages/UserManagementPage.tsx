
import { useState } from 'react'
import '../styles/UserManagement.css'
import {
  permissions,
  rolePermissions,
  type Permission,
  type StageHubUser,
  type UserRole
} from '../types/permissions'

/* Temporary Test Users */

const initialUsers: StageHubUser[] = [
  {
    id: '1',
    name: 'Demo Administrator',
    email: 'admin@stagehub.com',
    role: 'Administrator',
    permissions: [...rolePermissions.Administrator]
  },
  {
    id: '2',
    name: 'Test Performer',
    email: 'performer@stagehub.com',
    role: 'Performer',
    permissions: [...rolePermissions.Performer]
  },
  {
    id: '3',
    name: 'Test Stage Manager',
    email: 'manager@stagehub.com',
    role: 'Stage Manager',
    permissions: [...rolePermissions['Stage Manager']]
  }
]

function UserManagementPage() {
  const [users, setUsers] = useState<StageHubUser[]>(initialUsers)
  const [selectedUserId, setSelectedUserId] = useState('2')

  const selectedUser = users.find(user => user.id === selectedUserId)

  /* Update a User's Role */

  function changeRole(userId: string, role: UserRole) {
    setUsers(previous =>
      previous.map(user =>
        user.id === userId
          ? {
              ...user,
              role,
              permissions: [...rolePermissions[role]]
            }
          : user
      )
    )
  }

  /* Change an Individual Permission */

  function togglePermission(userId: string, permission: Permission) {
    setUsers(previous =>
      previous.map(user => {
        if (user.id !== userId) return user

        const alreadyAllowed = user.permissions.includes(permission)

        return {
          ...user,
          permissions: alreadyAllowed
            ? user.permissions.filter(item => item !== permission)
            : [...user.permissions, permission]
        }
      })
    )
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>User Management</h1>
          <p>Manage Stage Hub accounts, roles, and access permissions.</p>
        </div>
      </div>

      <div className="user-management-layout">
        <section className="user-list-panel">
          <h2>Users</h2>

          {users.map(user => (
            <button
              key={user.id}
              type="button"
              className={
                selectedUserId === user.id
                  ? 'user-list-item selected'
                  : 'user-list-item'
              }
              onClick={() => setSelectedUserId(user.id)}
            >
              <strong>{user.name}</strong>
              <span>{user.role}</span>
            </button>
          ))}
        </section>

        {selectedUser && (
          <section className="user-details-panel">
            <h2>{selectedUser.name}</h2>
            <p>{selectedUser.email}</p>

            <label htmlFor="user-role">Assigned Role</label>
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
              {Object.keys(rolePermissions).map(role => (
                <option key={role} value={role}>
                  {role}
                </option>
              ))}
            </select>

            <h3>Individual Permissions</h3>
            <p>
              Select which actions this user is allowed to perform.
            </p>

            <div className="permissions-grid">
              {permissions.map(permission => (
                <label
                  key={permission}
                  className="permission-item"
                >
                  <input
                    type="checkbox"
                    checked={selectedUser.permissions.includes(permission)}
                    onChange={() =>
                      togglePermission(selectedUser.id, permission)
                    }
                  />

                  <span>{permission.replace('.', ' / ')}</span>
                </label>
              ))}
            </div>

            <p className="permissions-note">
              Changes are stored temporarily for this demo session.
              They are not saved to the database.
            </p>
          </section>
        )}
      </div>
    </div>
  )
}

export default UserManagementPage
