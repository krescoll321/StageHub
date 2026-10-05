import { useState } from 'react'
import Sidebar from './components/Sidebar'
import DashboardPage from './pages/DashboardPage'
import SchedulePage from './pages/SchedulePage'
import RosterPage from './pages/RosterPage'
import AttendancePage from './pages/AttendancePage'
import ReportsPage from './pages/ReportsPage'
import './App.css'

function App() {
  const [currentPage, setCurrentPage] = useState('Dashboard')

  return (
    <div className="app-layout">
      <Sidebar
        currentPage={currentPage}
        onPageChange={setCurrentPage}
      />

      <main className="main-content">
        {currentPage === 'Dashboard' ? (
          <DashboardPage />
        ) : currentPage === 'Schedule' ? (
          <SchedulePage />
        ) : currentPage === 'Roster' ? (
          <RosterPage />
        ) : currentPage === 'Attendance' ? (
          <AttendancePage />
        ) : currentPage === 'Reports' ? (
          <ReportsPage />
        ) : (
          <h1>Page Not Found</h1>
        )}
      </main>
    </div>
  )
}

export default App