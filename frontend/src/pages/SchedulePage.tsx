import { useState } from 'react'
import { rehearsalScenes, performerConflicts } from '../data/rehearsalData'

function SchedulePage() {
  const [selectedAct, setSelectedAct] = useState(1)
  const [selectedScene, setSelectedScene] = useState('Scene 1')

  const [rehearsalDate, setRehearsalDate] = useState('')
  const [startTime, setStartTime] = useState('')
  const [endTime, setEndTime] = useState('')

  // Get all unique acts
  const acts = [...new Set(rehearsalScenes.map((scene) => scene.act))]

  // Get scenes belonging to selected act
  const scenesForSelectedAct = rehearsalScenes.filter(
    (scene) => scene.act === selectedAct
  )

  // Get selected scene
  const currentScene = scenesForSelectedAct.find(
    (scene) => scene.scene === selectedScene
  )

  // Make sure end time is after start time
  const hasValidTime =
    startTime === '' ||
    endTime === '' ||
    startTime < endTime

  // Check if a performer has a conflict for a specific time
  const hasConflictAtTime = (
    performer: string,
    date: string,
    checkStartTime: string,
    checkEndTime: string
  ) => {
    return performerConflicts.some((conflict) => {
      const samePerformer = conflict.performer === performer
      const sameDate = conflict.date === date

      const timeOverlap =
        checkStartTime < conflict.endTime &&
        checkEndTime > conflict.startTime

      return samePerformer && sameDate && timeOverlap
    })
  }

  // Check the manually selected rehearsal time
  const hasConflict = (performer: string) => {
    return hasConflictAtTime(
      performer,
      rehearsalDate,
      startTime,
      endTime
    )
  }

  // Count conflicts for the manually selected time
  const conflictCount = currentScene
    ? currentScene.cast.filter((castMember) =>
        hasConflict(castMember.performer)
      ).length
    : 0

  // Possible one-hour rehearsal slots
  const possibleTimeSlots = [
    {
      startTime: '17:00',
      endTime: '18:00',
      label: '5:00 PM - 6:00 PM'
    },
    {
      startTime: '18:00',
      endTime: '19:00',
      label: '6:00 PM - 7:00 PM'
    },
    {
      startTime: '19:00',
      endTime: '20:00',
      label: '7:00 PM - 8:00 PM'
    },
    {
      startTime: '20:00',
      endTime: '21:00',
      label: '8:00 PM - 9:00 PM'
    },
    {
      startTime: '21:00',
      endTime: '22:00',
      label: '9:00 PM - 10:00 PM'
    }
  ]

  // Check every possible time slot
  const timeSlotResults = possibleTimeSlots.map((timeSlot) => {
    const conflicts = currentScene
      ? currentScene.cast.filter((castMember) =>
          hasConflictAtTime(
            castMember.performer,
            rehearsalDate,
            timeSlot.startTime,
            timeSlot.endTime
          )
        ).length
      : 0

    return {
      ...timeSlot,
      conflicts
    }
  })

  // Automatically fill the selected start/end time
  const selectTimeSlot = (slotStart: string, slotEnd: string) => {
    setStartTime(slotStart)
    setEndTime(slotEnd)
  }

  return (
    <div>
      <h1>Rehearsal Scheduler</h1>

      <p>
        Select an act, scene, date, and time to check performer availability.
      </p>

      <div>
        <label>Act </label>

        <select
          value={selectedAct}
          onChange={(event) => {
            setSelectedAct(Number(event.target.value))
            setSelectedScene('Scene 1')
          }}
        >
          {acts.map((act) => (
            <option key={act} value={act}>
              Act {act}
            </option>
          ))}
        </select>
      </div>

      <div>
        <label>Scene </label>

        <select
          value={selectedScene}
          onChange={(event) =>
            setSelectedScene(event.target.value)
          }
        >
          {scenesForSelectedAct.map((scene) => (
            <option
              key={scene.id}
              value={scene.scene}
            >
              {scene.scene}
            </option>
          ))}
        </select>
      </div>

      <div>
        <label>Date </label>

        <input
          type="date"
          value={rehearsalDate}
          onChange={(event) =>
            setRehearsalDate(event.target.value)
          }
        />
      </div>

      <div>
        <label>Start Time </label>

        <input
          type="time"
          value={startTime}
          onChange={(event) =>
            setStartTime(event.target.value)
          }
        />
      </div>

      <div>
        <label>End Time </label>

        <input
          type="time"
          value={endTime}
          onChange={(event) =>
            setEndTime(event.target.value)
          }
        />

        {!hasValidTime && (
          <p>End time must be after start time.</p>
        )}
      </div>

      {rehearsalDate &&
        startTime &&
        endTime &&
        hasValidTime &&
        currentScene && (
          <div>
            <h2>Rehearsal Availability</h2>

            {conflictCount === 0 ? (
              <p>
                <strong>
                  All required performers are available.
                </strong>
              </p>
            ) : (
              <p>
                <strong>
                  {conflictCount} of{' '}
                  {currentScene.cast.length} performers
                  have a conflict.
                </strong>
              </p>
            )}
          </div>
        )}

      <h2>Required Cast</h2>

      {currentScene ? (
        <ul>
          {currentScene.cast.map((castMember) => {
            const conflict = hasConflict(
              castMember.performer
            )

            return (
              <li key={castMember.character}>
                {castMember.character} —{' '}
                {castMember.performer}
                {' — '}

                {rehearsalDate &&
                startTime &&
                endTime &&
                hasValidTime ? (
                  conflict ? (
                    <strong>Conflict</strong>
                  ) : (
                    <strong>Available</strong>
                  )
                ) : (
                  <span>
                    Select a valid date and time
                  </span>
                )}
              </li>
            )
          })}
        </ul>
      ) : (
        <p>No scene selected.</p>
      )}

      <hr />

      <h2>Suggested Rehearsal Times</h2>

      {!rehearsalDate ? (
        <p>
          Select a date to view suggested rehearsal times.
        </p>
      ) : (
        <div>
          {timeSlotResults.map((timeSlot) => (
            <div key={timeSlot.startTime}>
              <strong>{timeSlot.label}</strong>

              {' — '}

              {timeSlot.conflicts === 0 ? (
                <span>Available</span>
              ) : (
                <span>
                  {timeSlot.conflicts}{' '}
                  {timeSlot.conflicts === 1
                    ? 'conflict'
                    : 'conflicts'}
                </span>
              )}

              {' '}

              <button
                onClick={() =>
                  selectTimeSlot(
                    timeSlot.startTime,
                    timeSlot.endTime
                  )
                }
              >
                Select
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

export default SchedulePage