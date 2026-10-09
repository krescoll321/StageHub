type SidebarProps = {
  currentPage: string
  onPageChange: (page: string) => void
}

function Sidebar({
  currentPage,
  onPageChange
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
            className={
              currentPage === page ? 'active' : ''
            }
            onClick={() => onPageChange(page)}
          >
            {page}
          </button>
        ))}
      </nav>
    </aside>
  )
}

export default Sidebar