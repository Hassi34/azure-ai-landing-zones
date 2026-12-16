// Shapes of the portal API (app/backend/portal_api/models.py).

export interface Agent {
  id: string;
  name: string;
  description: string;
}

export interface Conversation {
  id: string;
  agentId: string;
  agentName: string;
  state: string | null;
  messageCount: number;
  createdAt: string;
  updatedAt: string;
}

export interface ChatMessage {
  role: "user" | "agent";
  text: string;
}

export interface ConversationDetail extends Conversation {
  messages: ChatMessage[];
  historyAvailable: boolean;
}

export interface Turn {
  conversationId: string;
  taskId: string | null;
  state: string;
  pending: boolean;
  messages: ChatMessage[];
}

export interface PortalApi {
  listAgents(): Promise<Agent[]>;
  listConversations(): Promise<Conversation[]>;
  createConversation(agentId: string): Promise<Conversation>;
  getConversation(id: string): Promise<ConversationDetail>;
  deleteConversation(id: string): Promise<void>;
  sendMessage(conversationId: string, text: string): Promise<Turn>;
  getTask(conversationId: string, taskId: string): Promise<Turn>;
}

export const TASK_STATES = {
  inputRequired: "TASK_STATE_INPUT_REQUIRED",
  authRequired: "TASK_STATE_AUTH_REQUIRED",
  failed: "TASK_STATE_FAILED",
  rejected: "TASK_STATE_REJECTED",
  canceled: "TASK_STATE_CANCELED",
  completed: "TASK_STATE_COMPLETED",
} as const;
