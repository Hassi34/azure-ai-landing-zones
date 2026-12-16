import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { ApiError } from "../api/client";
import { MockApi } from "../api/mockApi";
import { renderPage } from "../test/render";
import { AgentsPage } from "./AgentsPage";

describe("AgentsPage", () => {
  it("lists the agents the backend returns", async () => {
    renderPage(new MockApi(), <AgentsPage />);
    expect(await screen.findByRole("heading", { name: "Staff knowledge assistant" })).toBeInTheDocument();
    expect(screen.getByText("Answers questions from policies, SOPs and the formulary.")).toBeInTheDocument();
  });

  it("says so when no agent is available", async () => {
    const api = new MockApi();
    api.agents = [];
    renderPage(api, <AgentsPage />);
    expect(await screen.findByText(/No agents are available to you yet/)).toBeInTheDocument();
  });

  it("starts a conversation and opens it", async () => {
    const api = new MockApi();
    renderPage(api, <AgentsPage />);
    await userEvent.click(await screen.findByRole("button", { name: "Chat with Staff knowledge assistant" }));
    expect(await screen.findByText("Opened conversation")).toBeInTheDocument();
    expect(api.conversations.size).toBe(1);
  });

  it("offers to sign in again when the session expired", async () => {
    const api = new MockApi();
    api.failNextWith = new ApiError(401, "sign in again to use the agents");
    renderPage(api, <AgentsPage />);
    expect(await screen.findByRole("alert")).toHaveTextContent("sign in again to use the agents");
    expect(screen.getByRole("button", { name: "Sign in again" })).toBeInTheDocument();
  });
});
