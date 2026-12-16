import { NavLink, Route, Routes } from "react-router";
import { useUser } from "./api/context";
import { AgentsPage } from "./pages/AgentsPage";
import { ChatPage } from "./pages/ChatPage";
import { HistoryPage } from "./pages/HistoryPage";

export function App() {
  const user = useUser();
  return (
    <div className="shell">
      <header className="topbar">
        <span className="brand">Zava agent portal</span>
        <nav aria-label="Main">
          <NavLink to="/" end>
            Agents
          </NavLink>
          <NavLink to="/history">History</NavLink>
        </nav>
        {user && (
          <span className="account">
            {user.name}{" "}
            <button type="button" className="link" onClick={user.signOut}>
              Sign out
            </button>
          </span>
        )}
      </header>
      <p className="notice">Synthetic data only. Do not enter real patient information.</p>
      <Routes>
        <Route path="/" element={<AgentsPage />} />
        <Route path="/history" element={<HistoryPage />} />
        <Route path="/conversations/:conversationId" element={<ChatPage />} />
        <Route path="*" element={<p className="page">Page not found.</p>} />
      </Routes>
    </div>
  );
}
