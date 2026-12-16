// HTTP client of the portal API. The user's access token goes in X-Portal-Authorization because Static Web
// Apps uses the Authorization header for its own token to the linked backend (portal ADR-0101).

import type { Agent, Conversation, ConversationDetail, PortalApi, Turn } from "./types";

export class ApiError extends Error {
  constructor(
    readonly status: number,
    message: string,
  ) {
    super(message);
  }

  get signInAgain(): boolean {
    return this.status === 401;
  }
}

export type TokenProvider = () => Promise<string>;

export class ApiClient implements PortalApi {
  constructor(
    private readonly baseUrl: string,
    private readonly getToken: TokenProvider,
    private readonly tokenHeader = "X-Portal-Authorization",
    private readonly fetchFn: typeof fetch = (...args) => fetch(...args),
  ) {}

  private async request<T>(method: string, path: string, body?: unknown): Promise<T> {
    const headers: Record<string, string> = {
      [this.tokenHeader]: `Bearer ${await this.getToken()}`,
      Accept: "application/json",
    };
    if (body !== undefined) {
      headers["Content-Type"] = "application/json";
    }
    const response = await this.fetchFn(`${this.baseUrl}${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
      credentials: "same-origin",
    });
    if (!response.ok) {
      let detail = `Request failed (HTTP ${response.status})`;
      try {
        const payload = (await response.json()) as { detail?: unknown };
        if (typeof payload.detail === "string") {
          detail = payload.detail;
        }
      } catch {
        // not JSON: keep the generic message
      }
      throw new ApiError(response.status, detail);
    }
    if (response.status === 204) {
      return undefined as T;
    }
    return (await response.json()) as T;
  }

  listAgents(): Promise<Agent[]> {
    return this.request("GET", "/agents");
  }

  listConversations(): Promise<Conversation[]> {
    return this.request("GET", "/conversations");
  }

  createConversation(agentId: string): Promise<Conversation> {
    return this.request("POST", "/conversations", { agentId });
  }

  getConversation(id: string): Promise<ConversationDetail> {
    return this.request("GET", `/conversations/${encodeURIComponent(id)}`);
  }

  deleteConversation(id: string): Promise<void> {
    return this.request("DELETE", `/conversations/${encodeURIComponent(id)}`);
  }

  sendMessage(conversationId: string, text: string): Promise<Turn> {
    return this.request("POST", `/conversations/${encodeURIComponent(conversationId)}/messages`, { text });
  }

  getTask(conversationId: string, taskId: string): Promise<Turn> {
    return this.request("GET", `/conversations/${encodeURIComponent(conversationId)}/tasks/${encodeURIComponent(taskId)}`);
  }
}
