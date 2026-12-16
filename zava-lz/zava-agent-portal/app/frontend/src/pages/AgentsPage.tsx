import { useEffect, useState } from "react";
import { useNavigate } from "react-router";
import { useApi } from "../api/context";
import type { Agent } from "../api/types";
import { ErrorBanner } from "./ErrorBanner";

/** The agents the user's app roles allow (the backend filters the API Center catalogue). */
export function AgentsPage() {
  const api = useApi();
  const navigate = useNavigate();
  const [agents, setAgents] = useState<Agent[] | null>(null);
  const [error, setError] = useState<unknown>(null);
  const [starting, setStarting] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    api
      .listAgents()
      .then((list) => active && setAgents(list))
      .catch((e: unknown) => active && setError(e));
    return () => {
      active = false;
    };
  }, [api]);

  async function start(agent: Agent) {
    setStarting(agent.id);
    setError(null);
    try {
      const conversation = await api.createConversation(agent.id);
      navigate(`/conversations/${encodeURIComponent(conversation.id)}`);
    } catch (e) {
      setError(e);
      setStarting(null);
    }
  }

  return (
    <main className="page">
      <h1>Agents</h1>
      <ErrorBanner error={error} />
      {agents === null && !error && <p>Loading agents…</p>}
      {agents?.length === 0 && <p>No agents are available to you yet. Ask AI-Platform-Ops for access.</p>}
      <ul className="cards">
        {agents?.map((agent) => (
          <li key={agent.id} className="card">
            <h2>{agent.name}</h2>
            <p>{agent.description}</p>
            <button type="button" onClick={() => start(agent)} disabled={starting !== null}>
              {starting === agent.id ? "Starting…" : `Chat with ${agent.name}`}
            </button>
          </li>
        ))}
      </ul>
    </main>
  );
}
