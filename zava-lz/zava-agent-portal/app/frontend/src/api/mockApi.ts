// In-browser stand-in for the portal API: Vitest tests and local UI work (config.json "mockApi": true on
// localhost only). Synthetic data, no network.

import type { Agent, ChatMessage, Conversation, ConversationDetail, PortalApi, Turn } from "./types";

export class MockApi implements PortalApi {
  agents: Agent[] = [
    { id: "ska-assistant-agent", name: "Staff knowledge assistant", description: "Answers questions from policies, SOPs and the formulary." },
  ];
  conversations = new Map<string, ConversationDetail>();
  /** Polls before a sent message completes; 0 answers at once. */
  pollsUntilDone = 0;
  failNextWith: Error | null = null;
  private polls = 0;
  private counter = 0;

  private now(): string {
    return new Date(Date.UTC(2026, 10, 16, 9, 0, this.counter++)).toISOString();
  }

  private check(): void {
    if (this.failNextWith) {
      const error = this.failNextWith;
      this.failNextWith = null;
      throw error;
    }
  }

  async listAgents(): Promise<Agent[]> {
    this.check();
    return [...this.agents];
  }

  async listConversations(): Promise<Conversation[]> {
    this.check();
    return [...this.conversations.values()].sort((a, b) => b.updatedAt.localeCompare(a.updatedAt));
  }

  async createConversation(agentId: string): Promise<Conversation> {
    this.check();
    const agent = this.agents.find((a) => a.id === agentId);
    if (!agent) {
      throw new Error("agent not found");
    }
    const at = this.now();
    const conversation: ConversationDetail = {
      id: `conv-${this.counter}`,
      agentId,
      agentName: agent.name,
      state: null,
      messageCount: 0,
      createdAt: at,
      updatedAt: at,
      messages: [],
      historyAvailable: true,
    };
    this.conversations.set(conversation.id, conversation);
    return conversation;
  }

  async getConversation(id: string): Promise<ConversationDetail> {
    this.check();
    const conversation = this.conversations.get(id);
    if (!conversation) {
      throw new Error("conversation not found");
    }
    return { ...conversation, messages: [...conversation.messages] };
  }

  async deleteConversation(id: string): Promise<void> {
    this.check();
    this.conversations.delete(id);
  }

  async sendMessage(conversationId: string, text: string): Promise<Turn> {
    this.check();
    const conversation = await this.getConversation(conversationId);
    const answer: ChatMessage = { role: "agent", text: `You asked: ${text}` };
    const stored = this.conversations.get(conversationId)!;
    stored.messages.push({ role: "user", text });
    stored.messageCount += 1;
    stored.updatedAt = this.now();
    this.polls = 0;
    if (this.pollsUntilDone > 0) {
      stored.state = "TASK_STATE_WORKING";
      this.pendingAnswer = answer;
      return { conversationId: conversation.id, taskId: "task-1", state: "TASK_STATE_WORKING", pending: true, messages: [] };
    }
    stored.messages.push(answer);
    stored.state = "TASK_STATE_COMPLETED";
    return { conversationId: conversation.id, taskId: "task-1", state: "TASK_STATE_COMPLETED", pending: false, messages: [answer] };
  }

  private pendingAnswer: ChatMessage | null = null;

  async getTask(conversationId: string, taskId: string): Promise<Turn> {
    this.check();
    this.polls += 1;
    const stored = this.conversations.get(conversationId)!;
    if (this.polls < this.pollsUntilDone || !this.pendingAnswer) {
      return { conversationId, taskId, state: "TASK_STATE_WORKING", pending: true, messages: [] };
    }
    const answer = this.pendingAnswer;
    this.pendingAnswer = null;
    stored.messages.push(answer);
    stored.state = "TASK_STATE_COMPLETED";
    return { conversationId, taskId, state: "TASK_STATE_COMPLETED", pending: false, messages: [answer] };
  }
}
