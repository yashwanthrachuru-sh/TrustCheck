import { Link, NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "../App.jsx";

/**
 * The top bar and the page frame.
 * Links change for a signed-in user, so nobody sees a dead page.
 */
export default function Layout({ children }) {
  const { user, signOut } = useAuth();
  const navigate = useNavigate();

  const handleSignOut = async () => {
    await signOut();
    navigate("/");
  };

  return (
    <div className="shell">
      <header className="topbar">
        <Link to="/" className="brand">
          <span className="brand-mark">TC</span>
          <span className="brand-text">
            <strong>TrustCheck</strong>
            <small>Trust-calibrated health information</small>
          </span>
        </Link>

        <nav className="nav">
          {user ? (
            <>
              <NavLink to="/chat">Chat</NavLink>
              <NavLink to="/history">History</NavLink>
              <NavLink to="/dashboard">Dashboard</NavLink>
              <NavLink to="/evaluation">Evaluation</NavLink>
              <NavLink to="/privacy">Privacy</NavLink>
              <button className="btn btn-ghost" onClick={handleSignOut}>
                Sign out
              </button>
            </>
          ) : (
            <>
              <NavLink to="/about">About &amp; safety</NavLink>
              <Link className="btn btn-ghost" to="/signin">
                Sign in
              </Link>
              <Link className="btn btn-primary" to="/register">
                Create account
              </Link>
            </>
          )}
        </nav>
      </header>

      <main className="main">{children}</main>

      <footer className="footer">
        <p>
          TrustCheck gives general health information only. It is not a diagnosis, not a
          medical device, and not a substitute for a doctor. In an emergency, call your
          local emergency number.
        </p>
        <p className="footer-note">
          Final-year B.Tech project · synthetic test data · no real patient records
        </p>
      </footer>
    </div>
  );
}
