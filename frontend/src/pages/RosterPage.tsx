
import { useState } from 'react'
import type { RehearsalScene } from '../data/rehearsalData'
import type { RosterMember } from '../types/roster'
import '../styles/Roster.css'

type RosterPageProps = {
  roster: RosterMember[]
  rehearsalScenes: RehearsalScene[]
  // resolves to false when the server refused the change
  onRosterChange: (roster: RosterMember[]) => Promise<boolean>
  canEdit: boolean
}

function RosterPage({
  roster,
  rehearsalScenes,
  onRosterChange,
  canEdit
}: RosterPageProps) {
  const [search, setSearch] = useState('')
  const [editingId, setEditingId] = useState<string | null>(null)
  const [performer, setPerformer] = useState('')
  const [character, setCharacter] = useState('')
  const [sceneIds, setSceneIds] = useState<string[]>([])
  const [showForm, setShowForm] = useState(false)

  const filteredRoster = roster.filter(member => {
    const query = search.trim().toLowerCase()

    return (
      member.performer.toLowerCase().includes(query) ||
      member.character.toLowerCase().includes(query)
    )
  })

  function resetForm() {
    setEditingId(null)
    setPerformer('')
    setCharacter('')
    setSceneIds([])
    setShowForm(false)
  }

  function editMember(member: RosterMember) {
    setEditingId(member.id)
    setPerformer(member.performer)
    setCharacter(member.character)
    setSceneIds([...member.sceneIds])
    setShowForm(true)
  }

  function toggleScene(sceneId: string) {
    setSceneIds(current =>
      current.includes(sceneId)
        ? current.filter(id => id !== sceneId)
        : [...current, sceneId]
    )
  }

  async function saveMember() {
    if (!canEdit) return

    const cleanPerformer = performer.trim()
    const cleanCharacter = character.trim()

    if (!cleanPerformer || !cleanCharacter) {
      alert('Please enter a performer and character.')
      return
    }

    if (sceneIds.length === 0) {
      alert('Please assign at least one scene.')
      return
    }

    const duplicate = roster.some(member =>
      member.id !== editingId &&
      member.performer.toLowerCase() === cleanPerformer.toLowerCase() &&
      member.character.toLowerCase() === cleanCharacter.toLowerCase()
    )

    if (duplicate) {
      alert('This performer and character assignment already exists.')
      return
    }

    const updatedMember: RosterMember = {
      id: editingId ?? crypto.randomUUID(),
      performer: cleanPerformer,
      character: cleanCharacter,
      sceneIds
    }

    const saved = await onRosterChange(
      editingId
        ? roster.map(member =>
            member.id === editingId ? updatedMember : member
          )
        : [...roster, updatedMember]
    )

    if (saved) {
      resetForm()
    }
  }

  async function deleteMember(member: RosterMember) {
    if (!canEdit) return

    const confirmed = window.confirm(
      `Remove ${member.performer} as ${member.character} from the roster?`
    )

    if (!confirmed) return

    const removed = await onRosterChange(
      roster.filter(item => item.id !== member.id)
    )

    if (removed && editingId === member.id) {
      resetForm()
    }
  }

  return (
    <div className="roster-page">
      <div className="page-header">
        <div>
          <h1>Cast Roster</h1>
          <p>Manage performers, characters, and scene assignments.</p>
        </div>

        {canEdit && (
          <button
            type="button"
            className="roster-primary-button"
            onClick={() => {
              resetForm()
              setShowForm(true)
            }}
          >
            + Add Cast Member
          </button>
        )}
      </div>

      <div className="roster-stats">
        <div className="roster-stat">
          <span>Cast Assignments</span>
          <strong>{roster.length}</strong>
        </div>

        <div className="roster-stat">
          <span>Unique Performers</span>
          <strong>
            {new Set(roster.map(member => member.performer)).size}
          </strong>
        </div>

        <div className="roster-stat">
          <span>Available Scenes</span>
          <strong>{rehearsalScenes.length}</strong>
        </div>
      </div>

      {canEdit && showForm && (
        <section className="roster-panel">
          <div className="roster-panel-heading">
            <h2>
              {editingId ? 'Edit Cast Member' : 'Add Cast Member'}
            </h2>
          </div>

          <div className="roster-form-grid">
            <div className="roster-field">
              <label htmlFor="roster-performer">Performer Name</label>
              <input
                id="roster-performer"
                value={performer}
                onChange={event => setPerformer(event.target.value)}
                placeholder="Enter performer name"
              />
            </div>

            <div className="roster-field">
              <label htmlFor="roster-character">Character</label>
              <input
                id="roster-character"
                value={character}
                onChange={event => setCharacter(event.target.value)}
                placeholder="Enter character name"
              />
            </div>
          </div>

          <div className="roster-scene-section">
            <h3>Assigned Scenes</h3>
            <p>Select the scenes this performer participates in.</p>

            <div className="roster-scene-list">
              {rehearsalScenes.map(scene => (
                <label key={scene.id} className="roster-scene-option">
                  <input
                    type="checkbox"
                    checked={sceneIds.includes(scene.id)}
                    onChange={() => toggleScene(scene.id)}
                  />
                  <span>
                    Act {scene.act} — {scene.scene}
                  </span>
                </label>
              ))}
            </div>
          </div>

          <div className="roster-form-actions">
            <button
              type="button"
              className="roster-primary-button"
              onClick={saveMember}
            >
              {editingId ? 'Save Changes' : 'Add Cast Member'}
            </button>

            <button
              type="button"
              className="roster-secondary-button"
              onClick={resetForm}
            >
              Cancel
            </button>
          </div>
        </section>
      )}

      <section className="roster-panel">
        <div className="roster-panel-heading">
          <h2>Cast Assignments</h2>
          <p>View performers and their assigned scenes.</p>
        </div>

        <div className="roster-search">
          <input
            type="search"
            value={search}
            onChange={event => setSearch(event.target.value)}
            placeholder="Search performers or characters..."
            aria-label="Search cast roster"
          />
        </div>

        {filteredRoster.length === 0 ? (
          <div className="roster-empty">
            No cast members found.
          </div>
        ) : (
          <div className="roster-table-wrapper">
            <table className="roster-table">
              <thead>
                <tr>
                  <th>Performer</th>
                  <th>Character</th>
                  <th>Assigned Scenes</th>
                  {canEdit && <th>Actions</th>}
                </tr>
              </thead>

              <tbody>
                {filteredRoster.map(member => (
                  <tr key={member.id}>
                    <td>
                      <strong>{member.performer}</strong>
                    </td>

                    <td>{member.character}</td>

                    <td>
                      {member.sceneIds.map(sceneId => {
                        const scene = rehearsalScenes.find(
                          item => item.id === sceneId
                        )

                        return (
                          <span
                            className="roster-scene-tag"
                            key={sceneId}
                          >
                            {scene
                              ? `Act ${scene.act} — ${scene.scene}`
                              : sceneId}
                          </span>
                        )
                      })}
                    </td>

                    {canEdit && (
                      <td>
                        <div className="roster-row-actions">
                          <button
                            type="button"
                            onClick={() => editMember(member)}
                          >
                            Edit
                          </button>

                          <button
                            type="button"
                            className="roster-delete-button"
                            onClick={() => deleteMember(member)}
                          >
                            Delete
                          </button>
                        </div>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  )
}

export default RosterPage
