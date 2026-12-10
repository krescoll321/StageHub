import { useEffect, useRef, useState } from 'react'
import type { StageHubUser } from '../types/permissions'

type RemoveUserModalProps = {
  user: StageHubUser
  onConfirm: () => Promise<void>
  onCancel: () => void
}

function RemoveUserModal({
  user,
  onConfirm,
  onCancel
}: RemoveUserModalProps) {
  const dialogRef = useRef<HTMLDialogElement>(null)
  const [removing, setRemoving] = useState(false)

  useEffect(() => {
    const dialog = dialogRef.current
    const previousOverflow = document.body.style.overflow

    dialog?.showModal()
    document.body.style.overflow = 'hidden'

    return () => {
      dialog?.close()
      document.body.style.overflow = previousOverflow
    }
  }, [])

  async function handleConfirm() {
    if (removing) return

    setRemoving(true)

    try {
      await onConfirm()
    } finally {
      setRemoving(false)
    }
  }

  return (
    <dialog
      ref={dialogRef}
      className="add-user-modal remove-user-modal"
      aria-labelledby="remove-user-title"
      onCancel={event => {
        event.preventDefault()
        if (!removing) onCancel()
      }}
    >
      <div className="remove-user-icon">!</div>

      <h2 id="remove-user-title">Remove User Account</h2>

      <p>
        Are you sure you want to remove this account
        from Stage Hub?
      </p>

      <div className="remove-user-account">
        <strong>{user.name}</strong>
        <span>{user.email}</span>
        <span>{user.role}</span>
      </div>

      <p className="remove-user-warning">
        This user will no longer be able to sign in.
        Existing rehearsal, attendance, and report
        records will be preserved.
      </p>

      <div className="remove-user-actions">
        <button
          type="button"
          className="remove-user-cancel"
          onClick={onCancel}
          disabled={removing}
          autoFocus
        >
          Cancel
        </button>

        <button
          type="button"
          className="remove-user-button"
          onClick={handleConfirm}
          disabled={removing}
        >
          {removing ? 'Removing...' : 'Remove User'}
        </button>
      </div>
    </dialog>
  )
}

export default RemoveUserModal