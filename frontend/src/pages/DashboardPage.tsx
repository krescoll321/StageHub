import type { PerformerConflict, RehearsalScene } from '../data/rehearsalData'
import '../styles/Dashboard.css'

type DashboardPageProps = {
  rehearsalScenes: RehearsalScene[]
  performerConflicts: PerformerConflict[]
}

function DashboardPage({
  rehearsalScenes,
  performerConflicts
}: DashboardPageProps) {
  const castMembers = rehearsalScenes.flatMap(
    (scene) => scene.cast
  )

  const uniquePerformers = castMembers.filter(
    (castMember, index, array) =>
      index ===
      array.findIndex(
        (member) =>
          member.performer === castMember.performer
      )
  )

  const totalPerformers = uniquePerformers.length
  const totalScenes = rehearsalScenes.length
  const totalConflicts = performerConflicts.length

  return (
    <div>
      <h1>Stage Hub Dashboard</h1>

      <p>ISU Theatre Rehearsal Management</p>

      <div className="dashboard-cards">

        <div className="dashboard-card">
          <h2>{totalPerformers}</h2>
          <p>Cast Members</p>
        </div>

        <div className="dashboard-card">
          <h2>{totalScenes}</h2>
          <p>Scenes</p>
        </div>

        <div className="dashboard-card">
          <h2>{totalConflicts}</h2>
          <p>Performer Conflicts</p>
        </div>

      </div>

      <h2>Project Overview</h2>

      <p>
        Use Schedule to check cast availability and find
        possible rehearsal times.
      </p>

      <p>
        Use Roster to view performers and their assigned
        characters.
      </p>

      <p>
        Use Attendance to track present, late, and absent
        performers.
      </p>
    </div>
  )
}

export default DashboardPage