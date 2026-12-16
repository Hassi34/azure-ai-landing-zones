import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { ApiError } from "../api/client";
import { MockApi } from "../api/mockApi";
import type { Turn } from "../api/types";
import { renderPage } from "../test/render";
import { ChatPage } from "./ChatPage";

async function openChat(api: MockApi, props: { pollIntervalMs?: number; maxPolls?: number } = {}) {
  const conversation = await api.createConversation("ska-assistant-agent");
  renderPage(api, <ChatPage pollIntervalMs={1} {...props} />, `/conversations/${conversation.id}`, "/conversations/:conversationId");
  await screen.findByRole("heading", { name: "Staff knowledge assistant" });
  return conversation.id;
}

describe("ChatPage", () => {
  it("sends a message and shows the agent's answer", async () => {
    const api = new MockApi();
    await openChat(api);
    await userEvent.type(screen.getByLabelText("Message"), "Visiting hours?");
    await userEvent.click(screen.getByRole("button", { name: "Send" }));
    expect(await screen.findByText("You asked: Visiting hours?")).toBeInTheDocument();
    expect(screen.getByText("Visiting hours?")).toBeInTheDocument();
    expect(screen.getByLabelText("Message")).toHaveValue("");
  });

  it("polls a long-running task until it completes", async () => {
    const api = new MockApi();
    api.pollsUntilDone = 3;
    await openChat(api);
    await userEvent.type(screen.getByLabelText("Message"), "Long question");
    await userEvent.click(screen.getByRole("button", { name: "Send" }));
    expect(await screen.findByText("You asked: Long question")).toBeInTheDocument();
    expect(screen.queryByRole("status")).not.toBeInTheDocument();
  });

  it("stops polling after the limit and says the agent is still working", async () => {
    const api = new MockApi();
    api.pollsUntilDone = 100;
    await openChat(api, { maxPolls: 2 });
    await userEvent.type(screen.getByLabelText("Message"), "Very long question");
    await userEvent.click(screen.getByRole("button", { name: "Send" }));
    expect(await screen.findByText(/still working/)).toBeInTheDocument();
  });

  it("shows the agent's question when it needs more input", async () => {
    const api = new MockApi();
    api.sendMessage = async (conversationId: string): Promise<Turn> => ({
      conversationId,
      taskId: "t1",
      state: "TASK_STATE_INPUT_REQUIRED",
      pending: false,
      messages: [{ role: "agent", text: "Which ward?" }],
    });
    await openChat(api);
    await userEvent.type(screen.getByLabelText("Message"), "Book a room");
    await userEvent.click(screen.getByRole("button", { name: "Send" }));
    expect(await screen.findByText("Which ward?")).toBeInTheDocument();
    expect(screen.getByRole("status")).toHaveTextContent("needs more information");
  });

  it("shows earlier messages and says when the agent can't provide them", async () => {
    const api = new MockApi();
    const conversation = await api.createConversation("ska-assistant-agent");
    api.conversations.get(conversation.id)!.messages.push({ role: "user", text: "Earlier question" });
    renderPage(api, <ChatPage />, `/conversations/${conversation.id}`, "/conversations/:conversationId");
    expect(await screen.findByText("Earlier question")).toBeInTheDocument();
    expect(screen.queryByText(/kept by the agent/)).not.toBeInTheDocument();

    api.conversations.get(conversation.id)!.historyAvailable = false;
    renderPage(api, <ChatPage />, `/conversations/${conversation.id}`, "/conversations/:conversationId");
    expect(await screen.findByText(/kept by the agent/)).toBeInTheDocument();
  });

  it("shows gateway refusals", async () => {
    const api = new MockApi();
    await openChat(api);
    api.failNextWith = new ApiError(403, "the gateway denied access to this agent");
    await userEvent.type(screen.getByLabelText("Message"), "Hello");
    await userEvent.click(screen.getByRole("button", { name: "Send" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("the gateway denied access to this agent");
    await waitFor(() => expect(screen.getByLabelText("Message")).toBeEnabled());
  });

  it("does not send an empty message", async () => {
    const api = new MockApi();
    await openChat(api);
    expect(screen.getByRole("button", { name: "Send" })).toBeDisabled();
  });
});
