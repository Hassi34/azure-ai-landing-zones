import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { MockApi } from "../api/mockApi";
import { renderPage } from "../test/render";
import { formatTime, HistoryPage } from "./HistoryPage";

describe("HistoryPage", () => {
  it("lists the user's conversations, newest first, with links", async () => {
    const api = new MockApi();
    const first = await api.createConversation("ska-assistant-agent");
    const second = await api.createConversation("ska-assistant-agent");
    await api.sendMessage(second.id, "hi");
    renderPage(api, <HistoryPage />, "/history", "/history");
    const rows = await screen.findAllByRole("row");
    expect(rows).toHaveLength(3); // header + 2
    expect(within(rows[1]!).getByRole("link")).toHaveAttribute("href", `/conversations/${second.id}`);
    expect(within(rows[1]!).getByText("1")).toBeInTheDocument();
    expect(within(rows[2]!).getByRole("link")).toHaveAttribute("href", `/conversations/${first.id}`);
  });

  it("deletes a conversation after confirmation", async () => {
    const api = new MockApi();
    await api.createConversation("ska-assistant-agent");
    renderPage(api, <HistoryPage />, "/history", "/history");
    await userEvent.click(await screen.findByRole("button", { name: "Delete conversation with Staff knowledge assistant" }));
    await userEvent.click(screen.getByRole("button", { name: "Confirm delete" }));
    expect(await screen.findByText(/No conversations yet/)).toBeInTheDocument();
    expect(api.conversations.size).toBe(0);
  });

  it("keeps the conversation when the user changes their mind", async () => {
    const api = new MockApi();
    await api.createConversation("ska-assistant-agent");
    renderPage(api, <HistoryPage />, "/history", "/history");
    await userEvent.click(await screen.findByRole("button", { name: /Delete conversation/ }));
    await userEvent.click(screen.getByRole("button", { name: "Keep" }));
    expect(api.conversations.size).toBe(1);
  });

  it("formats times and passes through unparseable values", () => {
    expect(formatTime("not a date")).toBe("not a date");
    expect(formatTime("2026-11-16T09:00:00Z")).not.toBe("2026-11-16T09:00:00Z");
  });
});
