import '../styles/Sidebar.css'

type SidebarProps = {
  currentPage: string
  onPageChange: (page: string) => void
  onLogout: () => void
}

function Sidebar({
  currentPage,
  onPageChange,
  onLogout
}: SidebarProps) {
  const pages = [
    'Dashboard',
    'Schedule',
    'Roster',
    'Attendance',
    'Reports'
  ]

  return (
    <aside className="sidebar">
      <div className="sidebar-brand">
        <span>ISU THEATRE</span>
        <h2>Stage Hub</h2>
      </div>

      <nav className="sidebar-nav">
        {pages.map((page) => (
          <button
            key={page}
            className={currentPage === page ? 'active' : ''}
            onClick={() => onPageChange(page)}
          >
            {page}
          </button>
        ))}
      </nav>

      <div className="sidebar-footer">
        <div className="sidebar-user">
          <div className="sidebar-avatar">D</div>

          <div className="sidebar-user-info">
            <strong>Demo User</strong>
            <span>Demo Account</span>
          </div>
        </div>

        <button
          className="sidebar-logout"
          onClick={onLogout}
        >
          Log Out
        </button>
      </div>
    </aside>
  )
}

export default Sidebar
