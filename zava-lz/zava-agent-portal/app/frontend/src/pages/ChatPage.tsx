import { useCallback, useEffect, useRef, useState, type FormEvent } from "react";
import { Link, useParams } from "react-router";
import { useApi } from "../api/context";
import { TASK_STATES, type ChatMessage, type ConversationDetail, type Turn } from "../api/types";
import { ErrorBanner } from "./ErrorBanner";

const MAX_CHARS = 4000;
const UNFINISHED = new Set<string>([TASK_STATES.failed, TASK_STATES.rejected, TASK_STATES.canceled]);

interface Props {
  /** Delay between polls of a long-running agent task (portal ADR-0102). */
  pollIntervalMs?: number;
  /** Give up polling after this many attempts (about five minutes by default). */
  maxPolls?: number;
}

const sleep = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));

export function ChatPage({ pollIntervalMs = 2000, maxPolls = 150 }: Props) {
  const api = useApi();
  const { conversationId = "" } = useParams();
  const [conversation, setConversation] = useState<ConversationDetail | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const [status, setStatus] = useState<string | null>(null);
  const [error, setError] = useState<unknown>(null);
  const mounted = useRef(true);

  useEffect(() => {
    mounted.current = true;
    api
      .getConversation(conversationId)
      .then((detail) => {
        if (mounted.current) {
          setConversation(detail);
          setMessages(detail.messages);
        }
      })
      .catch((e: unknown) => mounted.current && setError(e));
    return () => {
      mounted.current = false;
    };
  }, [api, conversationId]);

  const finish = useCallback((turn: Turn) => {
    setMessages((current) => [...current, ...turn.messages]);
    if (UNFINISHED.has(turn.state)) {
      setStatus("The agent could not complete this request.");
    } else if (turn.state === TASK_STATES.inputRequired) {
      setStatus("The agent needs more information: reply below.");
    } else if (turn.state === TASK_STATES.authRequired) {
      setStatus("The agent needs additional authorisation that the portal can't provide.");
    } else {
      setStatus(null);
    }
  }, []);

  async function send(event: FormEvent) {
    event.preventDefault();
    const text = draft.trim();
    if (!text || busy) {
      return;
    }
    setBusy(true);
    setError(null);
    setStatus(null);
    setDraft("");
    setMessages((current) => [...current, { role: "user", text }]);
    try {
      let turn = await api.sendMessage(conversationId, text);
      let polls = 0;
      while (turn.pending && turn.taskId && polls < maxPolls && mounted.current) {
        setStatus("The agent is working…");
        await sleep(pollIntervalMs);
        turn = await api.getTask(conversationId, turn.taskId);
        polls += 1;
      }
      if (!mounted.current) {
        return;
      }
      if (turn.pending) {
        setStatus("The agent is still working. Open this conversation again later to see the answer.");
      } else {
        finish(turn);
      }
    } catch (e) {
      if (mounted.current) {
        setError(e);
        setStatus(null);
      }
    } finally {
      if (mounted.current) {
        setBusy(false);
      }
    }
  }

  return (
    <main className="page chat">
      <p>
        <Link to="/history">← All conversations</Link>
      </p>
      <h1>{conversation?.agentName ?? "Conversation"}</h1>
      <ErrorBanner error={error} />
      {conversation && !conversation.historyAvailable && (
        <p className="hint">Earlier messages are kept by the agent and can't be shown here.</p>
      )}
      <ol className="messages" aria-label="Messages">
        {messages.map((message, index) => (
          <li key={index} className={`message ${message.role}`}>
            <span className="who">{message.role === "user" ? "You" : conversation?.agentName ?? "Agent"}</span>
            <p>{message.text}</p>
          </li>
        ))}
      </ol>
      {status && (
        <p className="status" role="status">
          {status}
        </p>
      )}
      <form onSubmit={send} className="composer">
        <label htmlFor="message">Message</label>
        <textarea
          id="message"
          value={draft}
          maxLength={MAX_CHARS}
          rows={3}
          onChange={(event) => setDraft(event.target.value)}
          disabled={busy || !conversation}
        />
        <button type="submit" disabled={busy || !conversation || draft.trim() === ""}>
          {busy ? "Waiting for the agent…" : "Send"}
        </button>
      </form>
    </main>
  );
}
