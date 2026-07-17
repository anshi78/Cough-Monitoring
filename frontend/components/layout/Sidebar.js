// Responsive Sidebar — fixed desktop, collapsible tablet, drawer on mobile
import { Home, Mic, History, Wind, BarChart2, Activity, Menu, X } from 'lucide-react';

const NAV_ITEMS = [
  { id: 'dashboard', icon: Home, label: 'Dashboard' },
  { id: 'monitor', icon: Mic, label: 'Monitor' },
  { id: 'history', icon: History, label: 'History' },
  { id: 'environment', icon: Wind, label: 'Environment' },
  { id: 'analytics', icon: BarChart2, label: 'Analytics' },
];

const Sidebar = ({ page, setPage, sessionActive, sessionId, mobileOpen, setMobileOpen }) => {
  const handleNavClick = (id) => {
    setPage(id);
    if (setMobileOpen) setMobileOpen(false);
  };

  return (
    <>
      {/* Mobile hamburger */}
      <button
        className="mobile-menu-btn"
        onClick={() => setMobileOpen && setMobileOpen(!mobileOpen)}
        aria-label={mobileOpen ? 'Close menu' : 'Open menu'}
      >
        {mobileOpen ? <X size={20} /> : <Menu size={20} />}
      </button>

      {/* Mobile backdrop */}
      <div
        className={`sidebar-backdrop ${mobileOpen ? 'visible' : ''}`}
        onClick={() => setMobileOpen && setMobileOpen(false)}
        aria-hidden="true"
      />

      {/* Sidebar */}
      <aside className={`sidebar ${mobileOpen ? 'open' : ''}`} role="navigation" aria-label="Main navigation">
        {/* Logo */}
        <div className="sidebar-logo">
          <div className="sidebar-logo-inner">
            <div className="sidebar-logo-icon">
              <Activity size={18} color="#fff" />
            </div>
            <div className="sidebar-logo-text">
              <h1>CoughWatch</h1>
              <span>Health Monitor</span>
            </div>
          </div>
        </div>

        {/* Navigation */}
        <nav className="sidebar-nav">
          {NAV_ITEMS.map(({ id, icon: Icon, label }) => (
            <button
              key={id}
              onClick={() => handleNavClick(id)}
              className={`sidebar-nav-btn ${page === id ? 'active' : ''}`}
              aria-current={page === id ? 'page' : undefined}
            >
              <Icon size={18} />
              <span>{label}</span>
            </button>
          ))}
        </nav>

        {/* Session status */}
        <div className={`sidebar-session ${sessionActive ? 'active' : ''}`}>
          <div className="sidebar-session-header">
            <div className="sidebar-session-dot" />
            <span className="sidebar-session-label">
              {sessionActive ? 'Session Active' : 'No Session'}
            </span>
          </div>
          <div className="sidebar-session-sub">
            {sessionActive ? `ID: #${sessionId}` : 'Inactive'}
          </div>
        </div>
      </aside>
    </>
  );
};

export default Sidebar;
