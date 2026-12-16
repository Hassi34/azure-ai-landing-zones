import { describe, expect, it, vi } from "vitest";
import { ApiClient, ApiError } from "./client";

function client(response: Response) {
  const fetchFn = vi.fn(async (_input: RequestInfo | URL, _init?: RequestInit) => response);
  return { api: new ApiClient("/api", async () => "user-token", "X-Portal-Authorization", fetchFn as typeof fetch), fetchFn };
}

describe("ApiClient", () => {
  it("sends the user's token in the portal header, not Authorization", async () => {
    const { api, fetchFn } = client(new Response(JSON.stringify([]), { status: 200 }));
    await api.listAgents();
    const [url, init] = fetchFn.mock.calls[0]!;
    expect(url).toBe("/api/agents");
    const headers = init!.headers as Record<string, string>;
    expect(headers["X-Portal-Authorization"]).toBe("Bearer user-token");
    expect(headers.Authorization).toBeUndefined();
    expect(init!.credentials).toBe("same-origin");
  });

  it("posts JSON bodies and encodes path segments", async () => {
    const { api, fetchFn } = client(new Response(JSON.stringify({ pending: false }), { status: 200 }));
    await api.sendMessage("a/b", "hello");
    const [url, init] = fetchFn.mock.calls[0]!;
    expect(url).toBe("/api/conversations/a%2Fb/messages");
    expect(init!.method).toBe("POST");
    expect(JSON.parse(init!.body as string)).toEqual({ text: "hello" });
    expect((init!.headers as Record<string, string>)["Content-Type"]).toBe("application/json");
  });

  it("returns nothing for 204", async () => {
    const { api } = client(new Response(null, { status: 204 }));
    await expect(api.deleteConversation("c1")).resolves.toBeUndefined();
  });

  it("turns error responses into ApiError with the backend's detail", async () => {
    const { api } = client(new Response(JSON.stringify({ detail: "sign in again to use the agents" }), { status: 401 }));
    const error = await api.listAgents().catch((e: unknown) => e);
    expect(error).toBeInstanceOf(ApiError);
    expect((error as ApiError).status).toBe(401);
    expect((error as ApiError).signInAgain).toBe(true);
    expect((error as ApiError).message).toBe("sign in again to use the agents");
  });

  it("keeps a generic message when the error body isn't JSON", async () => {
    const { api } = client(new Response("<html>", { status: 502 }));
    await expect(api.listConversations()).rejects.toThrow("Request failed (HTTP 502)");
  });
});
