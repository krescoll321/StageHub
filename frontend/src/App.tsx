
import { useState } from 'react'
import Sidebar from './components/Sidebar'
import DashboardPage from './pages/DashboardPage'
import SchedulePage from './pages/SchedulePage'
import RosterPage from './pages/RosterPage'
import AttendancePage from './pages/AttendancePage'
import ReportsPage from './pages/ReportsPage'
import LoginPage from './pages/LoginPage'
import './App.css'

function App() {
  const [currentPage, setCurrentPage] = useState('Dashboard')
  const [isLoggedIn, setIsLoggedIn] = useState(false)

  // Temporary demo login
  function handleLogin(email: string, password: string) {
    if (email === 'demo@stagehub.com' && password === 'demo123') {
      setIsLoggedIn(true)
      setCurrentPage('Dashboard')
    } else {
      alert('Invalid demo credentials')
    }
  }

  function handleLogout() {
    setIsLoggedIn(false)
    setCurrentPage('Dashboard')
  }

  if (!isLoggedIn) {
    return <LoginPage onLogin={handleLogin} />
  }

  return (
    <div className="app-layout">
      <Sidebar
        currentPage={currentPage}
        onPageChange={setCurrentPage}
        onLogout={handleLogout}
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
