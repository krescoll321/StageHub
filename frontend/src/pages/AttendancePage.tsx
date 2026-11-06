import { useState } from 'react'
import '../styles/Attendance.css'
import type { RehearsalScene } from '../data/rehearsalData'

type AttendanceStatus =
  | 'Present'
  | 'Late'
  | 'Absent'
  | 'Not Marked'

type AttendancePageProps = {
  rehearsalScenes: RehearsalScene[]
}

function AttendancePage({ rehearsalScenes }: AttendancePageProps) {
  const castMembers = rehearsalScenes.flatMap(
    (scene) => scene.cast
  )

  const uniqueCastMembers = castMembers.filter(
    (castMember, index, array) =>
      index ===
      array.findIndex(
        (member) =>
          member.performer === castMember.performer
      )
  )

  const [attendance, setAttendance] = useState<
    Record<string, AttendanceStatus>
  >({})

  const updateAttendance = (
    performer: string,
    status: AttendanceStatus
  ) => {
    setAttendance((previousAttendance) => ({
      ...previousAttendance,
      [performer]: status
    }))
  }

  const presentCount = uniqueCastMembers.filter(
    (castMember) =>
      attendance[castMember.performer] === 'Present'
  ).length

  const lateCount = uniqueCastMembers.filter(
    (castMember) =>
      attendance[castMember.performer] === 'Late'
  ).length

  const absentCount = uniqueCastMembers.filter(
    (castMember) =>
      attendance[castMember.performer] === 'Absent'
  ).length

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Attendance</h1>
          <p>Track performer attendance for rehearsal.</p>
        </div>
      </div>

      <div className="attendance-summary">
        <div className="summary-item">
          <span className="status-badge present">
            Present
          </span>
          <strong>{presentCount}</strong>
        </div>

        <div className="summary-item">
          <span className="status-badge late">
            Late
          </span>
          <strong>{lateCount}</strong>
        </div>

        <div className="summary-item">
          <span className="status-badge absent">
            Absent
          </span>
          <strong>{absentCount}</strong>
        </div>
      </div>

      <table>
        <thead>
          <tr>
            <th>Performer</th>
            <th>Character</th>
            <th>Status</th>
          </tr>
        </thead>

        <tbody>
          {uniqueCastMembers.map((castMember) => {
            const currentStatus =
              attendance[castMember.performer] ||
              'Not Marked'

            return (
              <tr key={castMember.performer}>
                <td>
                  <strong>
                    {castMember.performer}
                  </strong>
                </td>

                <td>{castMember.character}</td>

                <td>
                  <select
                    value={currentStatus}
                    onChange={(event) =>
                      updateAttendance(
                        castMember.performer,
                        event.target
                          .value as AttendanceStatus
                      )
                    }
                  >
                    <option value="Not Marked">
                      Not Marked
                    </option>

                    <option value="Present">
                      Present
                    </option>

                    <option value="Late">
                      Late
                    </option>

                    <option value="Absent">
                      Absent
                    </option>
                  </select>

                  <span
                    className={`status-badge ${currentStatus
                      .toLowerCase()
                      .replace(' ', '-')}`}
                  >
                    {currentStatus}
                  </span>
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}

export default AttendancePage