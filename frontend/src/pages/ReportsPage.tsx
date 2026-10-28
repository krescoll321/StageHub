import { useState } from 'react'
import '../styles/Report.css'

type RehearsalReport = {
  date: string
  staffPresent: string
  calledToday: string
  late: string
  absent: string
  injuries: string
  illnesses: string
  timekeeping: string
  productionNotes: string
  rehearsalNotes: string
}

function ReportsPage() {
  const [date, setDate] = useState('')
  const [staffPresent, setStaffPresent] = useState('')
  const [calledToday, setCalledToday] = useState('')
  const [late, setLate] = useState('')
  const [absent, setAbsent] = useState('')
  const [injuries, setInjuries] = useState('')
  const [illnesses, setIllnesses] = useState('')
  const [timekeeping, setTimekeeping] = useState('')
  const [productionNotes, setProductionNotes] = useState('')
  const [rehearsalNotes, setRehearsalNotes] = useState('')

  const [report, setReport] = useState<RehearsalReport | null>(null)

  const generateReport = () => {
    const newReport: RehearsalReport = {
      date,
      staffPresent,
      calledToday,
      late,
      absent,
      injuries,
      illnesses,
      timekeeping,
      productionNotes,
      rehearsalNotes
    }

    setReport(newReport)
  }

  return (
    <div>
      <h1>Rehearsal Reports</h1>

      <p>
        Create and review a rehearsal report for the production.
      </p>

      <div className="report-form">
        <div>
          <label>Date</label>

          <input
            type="date"
            value={date}
            onChange={(event) => setDate(event.target.value)}
          />
        </div>

        <div>
          <label>Staff Present</label>

          <input
            type="text"
            placeholder="Stage manager, director..."
            value={staffPresent}
            onChange={(event) =>
              setStaffPresent(event.target.value)
            }
          />
        </div>

        <div>
          <label>Called Today</label>

          <input
            type="text"
            placeholder="Cast or groups called"
            value={calledToday}
            onChange={(event) =>
              setCalledToday(event.target.value)
            }
          />
        </div>

        <div className="report-row">
          <div>
            <label>Late</label>

            <input
              type="text"
              placeholder="None"
              value={late}
              onChange={(event) =>
                setLate(event.target.value)
              }
            />
          </div>

          <div>
            <label>Absent</label>

            <input
              type="text"
              placeholder="None"
              value={absent}
              onChange={(event) =>
                setAbsent(event.target.value)
              }
            />
          </div>
        </div>

        <div className="report-row">
          <div>
            <label>Injuries</label>

            <input
              type="text"
              placeholder="None"
              value={injuries}
              onChange={(event) =>
                setInjuries(event.target.value)
              }
            />
          </div>

          <div>
            <label>Illnesses</label>

            <input
              type="text"
              placeholder="None"
              value={illnesses}
              onChange={(event) =>
                setIllnesses(event.target.value)
              }
            />
          </div>
        </div>

        <div>
          <label>Timekeeping</label>

          <textarea
            placeholder="Start time, breaks, end time..."
            value={timekeeping}
            onChange={(event) =>
              setTimekeeping(event.target.value)
            }
          />
        </div>

        <div>
          <label>Production Notes</label>

          <textarea
            placeholder="Costumes, props, lighting, sound..."
            value={productionNotes}
            onChange={(event) =>
              setProductionNotes(event.target.value)
            }
          />
        </div>

        <div>
          <label>Rehearsal Notes</label>

          <textarea
            placeholder="General notes from rehearsal..."
            value={rehearsalNotes}
            onChange={(event) =>
              setRehearsalNotes(event.target.value)
            }
          />
        </div>

        <button onClick={generateReport}>
          Generate Report
        </button>
      </div>

      {report && (
        <div className="report-preview">
          <div className="report-preview-header">
            <div>
              <p className="report-label">STAGE HUB</p>
              <h2>Rehearsal Report</h2>
            </div>

            <strong>
              {report.date ? new Date('${report.data}T00:00:00'
              ).toLocaleDateString('en-US', {
                year: 'numeric',
                month: 'long',
                day: 'numeric'
              }) : 'No date selected'}
            </strong>
          </div>

          <div className="report-section">
            <h3>Attendance</h3>

            <p>
              <strong>Staff Present:</strong>{' '}
              {report.staffPresent || 'None listed'}
            </p>

            <p>
              <strong>Called Today:</strong>{' '}
              {report.calledToday || 'None listed'}
            </p>

            <p>
              <strong>Late:</strong>{' '}
              {report.late || 'None'}
            </p>

            <p>
              <strong>Absent:</strong>{' '}
              {report.absent || 'None'}
            </p>
          </div>

          <div className="report-section">
            <h3>Health</h3>

            <p>
              <strong>Injuries:</strong>{' '}
              {report.injuries || 'None'}
            </p>

            <p>
              <strong>Illnesses:</strong>{' '}
              {report.illnesses || 'None'}
            </p>
          </div>

          <div className="report-section">
            <h3>Timekeeping</h3>

            <p>
              {report.timekeeping || 'No notes provided.'}
            </p>
          </div>

          <div className="report-section">
            <h3>Production Notes</h3>

            <p>
              {report.productionNotes || 'No notes provided.'}
            </p>
          </div>

          <div className="report-section">
            <h3>Rehearsal Notes</h3>

            <p>
              {report.rehearsalNotes || 'No notes provided.'}
            </p>
          </div>
          <div className= 'report-section'>
            <button onClick={() => setReport(null)}>New Report</button>
            </div>
        </div>
      )}
    </div>
  )
}

export default ReportsPage