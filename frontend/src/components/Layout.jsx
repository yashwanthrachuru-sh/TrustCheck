import { useEffect, useState } from "react";
import { Link, NavLink, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../App.jsx";
import {
  ActivityIcon,
  ChartIcon,
  CloseIcon,
  HistoryIcon,
  LockIcon,
  LogOutIcon,
  MenuIcon,
  MessageIcon,
  ShieldIcon,
  UserIcon,
} from "./Icons.jsx";

const USER_LINKS = [
  { to: "/chat", label: "Chat", icon: MessageIcon },
  { to: "/history", label: "History", icon: HistoryIcon },
  { to: "/profile", label: "Profile", icon: UserIcon },
  { to: "/dashboard", label: "Dashboard", icon: ActivityIcon },
  { to: "/evaluation", label: "Evaluation", icon: ChartIcon },
  { to: "/privacy", label: "Privacy", icon: LockIcon },
];

export default function Layout({ children }) {
  const { user, signOut } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [menuOpen, setMenuOpen] = useState(false);

  // Close the mobile menu when the route changes.
  useEffect(() => {
    setMenuOpen(false);
  }, [location.pathname]);

  const handleSignOut = async () => {
    await signOut();
    navigate("/");
  };

  const initials = user
    ? (user.display_name || user.email)
        .split(/\s+/)
        .map((part) => part[0])
        .join("")
        .slice(0, 2)
        .toUpperCase()
    : "";

  return (
    <div className="shell">
      <a className="skip-link" href="#main">
        Skip to content
      </a>

      <header className="topbar">
        <div className="topbar-inner">
          <Link to="/" className="brand" aria-label="TrustCheck home">
            <span className="brand-mark">
              <ShieldIcon size={20} />
            </span>
            <span className="brand-text">
              <strong>TrustCheck</strong>
              <small>Trust-calibrated health information</small>
            </span>
          </Link>

          <button
            type="button"
            className="menu-toggle"
            aria-label={menuOpen ? "Close menu" : "Open menu"}
            aria-expanded={menuOpen}
            onClick={() => setMenuOpen((open) => !open)}
          >
            {menuOpen ? <CloseIcon size={22} /> : <MenuIcon size={22} />}
          </button>

          <nav className={`nav ${menuOpen ? "nav-open" : ""}`} aria-label="Main">
            {user ? (
              <>
                <div className="nav-links">
                  {USER_LINKS.map((item) => {
                    const Icon = item.icon;
                    return (
                      <NavLink key={item.to} to={item.to} className="nav-link">
                        <Icon size={17} />
                        <span>{item.label}</span>
                      </NavLink>
                    );
                  })}
                </div>
                <div className="nav-user">
                  <span className="user-chip" title={user.email}>
                    <span className="avatar">{initials}</span>
                    <span className="user-chip-text">
                      <strong>{user.display_name}</strong>
                      <small>{user.email}</small>
                    </span>
                  </span>
                  <button type="button" className="btn btn-ghost btn-sm" onClick={handleSignOut}>
                    <LogOutIcon size={16} />
                    <span>Sign out</span>
                  </button>
                </div>
              </>
            ) : (
              <>
                <div className="nav-links">
                  <NavLink to="/about" className="nav-link">
                    About &amp; safety
                  </NavLink>
                </div>
                <div className="nav-user">
                  <Link className="btn btn-ghost btn-sm" to="/signin">
                    Sign in
                  </Link>
                  <Link className="btn btn-primary btn-sm" to="/register">
                    Create account
                  </Link>
                </div>
              </>
            )}
          </nav>
        </div>
      </header>

      <main className="main" id="main">
        {children}
      </main>

      <footer className="footer">
        <div className="footer-inner">
          <div className="footer-brand">
            <span className="brand-mark brand-mark-sm">
              <ShieldIcon size={16} />
            </span>
            <div>
              <strong>TrustCheck</strong>
              <p>
                General health information only. Not a diagnosis, not a medical device, and not
                a substitute for a doctor.
              </p>
            </div>
          </div>
          <div className="footer-meta">
            <p>In an emergency, call your local emergency number.</p>
            <p className="footer-note">
              Final-year B.Tech project · synthetic test data · no real patient records
            </p>
          </div>
        </div>
      </footer>
    </div>
  );
}
