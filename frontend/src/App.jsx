import { createContext, useContext, useEffect, useState } from "react";
import { Navigate, Route, Routes, useLocation } from "react-router-dom";
import { api } from "./api.js";
import Layout from "./components/Layout.jsx";
import { ToastProvider } from "./components/Toast.jsx";
import About from "./pages/About.jsx";
import Auth from "./pages/Auth.jsx";
import Chat from "./pages/Chat.jsx";
import Consent from "./pages/Consent.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import Evaluation from "./pages/Evaluation.jsx";
import History from "./pages/History.jsx";
import Landing from "./pages/Landing.jsx";
import Profile from "./pages/Profile.jsx";

const AuthContext = createContext(null);

/** Any page can call useAuth() to read the user or refresh it. */
export function useAuth() {
  return useContext(AuthContext);
}

function Protected({ children }) {
  const { user, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div className="page-loading" role="status">
        <span className="spinner" aria-hidden="true" />
        Checking your session…
      </div>
    );
  }
  if (!user) {
    // Remember where the user wanted to go, so login can send them back.
    return <Navigate to="/signin" replace state={{ from: location.pathname }} />;
  }
  return children;
}

export default function App() {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  const refreshUser = async () => {
    try {
      setUser(await api("/api/auth/me"));
    } catch {
      setUser(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refreshUser();
  }, []);

  const signOut = async () => {
    await api("/api/auth/logout", { method: "POST" });
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, setUser, loading, refreshUser, signOut }}>
      <ToastProvider>
        <Layout>
        <Routes>
          <Route path="/" element={<Landing />} />
          <Route path="/signin" element={<Auth mode="signin" />} />
          <Route path="/register" element={<Auth mode="register" />} />
          <Route path="/about" element={<About />} />
          <Route
            path="/chat"
            element={
              <Protected>
                <Chat />
              </Protected>
            }
          />
          <Route
            path="/chat/:conversationId"
            element={
              <Protected>
                <Chat />
              </Protected>
            }
          />
          <Route
            path="/history"
            element={
              <Protected>
                <History />
              </Protected>
            }
          />
          <Route
            path="/profile"
            element={
              <Protected>
                <Profile />
              </Protected>
            }
          />
          <Route
            path="/dashboard"
            element={
              <Protected>
                <Dashboard />
              </Protected>
            }
          />
          <Route
            path="/evaluation"
            element={
              <Protected>
                <Evaluation />
              </Protected>
            }
          />
          <Route
            path="/privacy"
            element={
              <Protected>
                <Consent />
              </Protected>
            }
          />
          <Route path="*" element={<Landing />} />
        </Routes>
        </Layout>
      </ToastProvider>
    </AuthContext.Provider>
  );
}
