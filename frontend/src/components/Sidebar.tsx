
import '../styles/Sidebar.css'
import type { StageHubUser } from '../types/permissions'

type SidebarProps = {
  currentPage: string
  onPageChange: (page: string) => void
  onLogout: () => void
  currentUser: StageHubUser
  allowedPages: string[]
}

function Sidebar({
  currentPage,
  onPageChange,
  onLogout,
  currentUser,
  allowedPages
}: SidebarProps) {
  return (
    <aside className="sidebar">
      <div className="sidebar-brand">
        <span>ISU THEATRE</span>
        <h2>Stage Hub</h2>
      </div>

      <nav className="sidebar-nav">
        {allowedPages.map(page => (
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
          <div className="sidebar-avatar">
            {currentUser.name.charAt(0)}
          </div>

          <div className="sidebar-user-info">
            <strong>{currentUser.name}</strong>
            <span>{currentUser.role}</span>
          </div>
        </div>

        <button className="sidebar-logout" onClick={onLogout}>
          Log Out
        </button>
      </div>
    </aside>
  )
}

export default Sidebar
