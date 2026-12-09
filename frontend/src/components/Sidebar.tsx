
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
  const initial =
    currentUser.name.trim().charAt(0).toUpperCase() || 'U'

  return (
    <aside className="sidebar">
      <div className="sidebar-brand">
        <span>ISU THEATRE</span>
        <h2>Stage Hub</h2>
      </div>

      <nav
        className="sidebar-nav"
        aria-label="Main navigation"
      >
        {allowedPages.map(page => (
          <button
            key={page}
            type="button"
            className={currentPage === page ? 'active' : ''}
            aria-current={
              currentPage === page ? 'page' : undefined
            }
            onClick={() => onPageChange(page)}
          >
            {page}
          </button>
        ))}
      </nav>

      <div className="sidebar-footer">
        <div className="sidebar-user">
          <div
            className="sidebar-avatar"
            aria-hidden="true"
          >
            {initial}
          </div>

          <div className="sidebar-user-info">
            <strong title={currentUser.name}>
              {currentUser.name}
            </strong>

            <span>{currentUser.role}</span>
          </div>
        </div>

        <button
          type="button"
          className="sidebar-logout"
          onClick={onLogout}
        >
          <svg
            width="17"
            height="17"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.8"
            strokeLinecap="round"
            strokeLinejoin="round"
            aria-hidden="true"
          >
            <path d="M10 17l5-5-5-5" />
            <path d="M15 12H3" />
            <path d="M15 3h4a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-4" />
          </svg>

          Log Out
        </button>
      </div>
    </aside>
  )
}

export default Sidebar
