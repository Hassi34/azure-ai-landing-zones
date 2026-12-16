import { useEffect, useState } from "react";
import { Link } from "react-router";
import { useApi } from "../api/context";
import type { Conversation } from "../api/types";
import { ErrorBanner } from "./ErrorBanner";

const formatter = new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "short" });

export function formatTime(iso: string): string {
  const date = new Date(iso);
  return Number.isNaN(date.getTime()) ? iso : formatter.format(date);
}

/** The signed-in user's conversations (the portal's per-user index in Cosmos DB). */
export function HistoryPage() {
  const api = useApi();
  const [conversations, setConversations] = useState<Conversation[] | null>(null);
  const [confirming, setConfirming] = useState<string | null>(null);
  const [error, setError] = useState<unknown>(null);

  useEffect(() => {
    let active = true;
    api
      .listConversations()
      .then((list) => active && setConversations(list))
      .catch((e: unknown) => active && setError(e));
    return () => {
      active = false;
    };
  }, [api]);

  async function remove(id: string) {
    setError(null);
    try {
      await api.deleteConversation(id);
      setConversations((current) => current?.filter((c) => c.id !== id) ?? null);
    } catch (e) {
      setError(e);
    } finally {
      setConfirming(null);
    }
  }

  return (
    <main className="page">
      <h1>Your conversations</h1>
      <ErrorBanner error={error} />
      {conversations === null && !error && <p>Loading conversations…</p>}
      {conversations?.length === 0 && (
        <p>
          No conversations yet. <Link to="/">Choose an agent</Link> to start one.
        </p>
      )}
      {conversations && conversations.length > 0 && (
        <table className="history">
          <thead>
            <tr>
              <th scope="col">Agent</th>
              <th scope="col">Last activity</th>
              <th scope="col">Messages</th>
              <th scope="col">
                <span className="visually-hidden">Actions</span>
              </th>
            </tr>
          </thead>
          <tbody>
            {conversations.map((c) => (
              <tr key={c.id}>
                <td>
                  <Link to={`/conversations/${encodeURIComponent(c.id)}`}>{c.agentName}</Link>
                </td>
                <td>{formatTime(c.updatedAt)}</td>
                <td>{c.messageCount}</td>
                <td>
                  {confirming === c.id ? (
                    <>
                      <button type="button" onClick={() => remove(c.id)}>
                        Confirm delete
                      </button>{" "}
                      <button type="button" className="link" onClick={() => setConfirming(null)}>
                        Keep
                      </button>
                    </>
                  ) : (
                    <button type="button" className="link" onClick={() => setConfirming(c.id)} aria-label={`Delete conversation with ${c.agentName}`}>
                      Delete
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      <p className="hint">Deleting removes the conversation from this list; the agent keeps its own records under its retention rules.</p>
    </main>
  );
}
