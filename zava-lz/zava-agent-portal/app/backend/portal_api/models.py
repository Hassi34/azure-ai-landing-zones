"""Request and response bodies of the portal API (camelCase JSON for the SPA)."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

from .a2a import AgentTurn, ChatMessage
from .catalogue import Agent
from .conversations import Conversation


class ApiModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


class AgentOut(ApiModel):
    id: str
    name: str
    description: str

    @classmethod
    def of(cls, agent: Agent) -> AgentOut:
        return cls(id=agent.id, name=agent.name, description=agent.description)


class ConversationOut(ApiModel):
    id: str
    agent_id: str
    agent_name: str
    state: str | None
    message_count: int
    created_at: str
    updated_at: str

    @classmethod
    def of(cls, conversation: Conversation) -> ConversationOut:
        return cls(
            id=conversation.id,
            agent_id=conversation.agent_id,
            agent_name=conversation.agent_name,
            state=conversation.task_state,
            message_count=conversation.message_count,
            created_at=conversation.created_at,
            updated_at=conversation.updated_at,
        )


class MessageOut(ApiModel):
    role: str
    text: str

    @classmethod
    def of(cls, message: ChatMessage) -> MessageOut:
        return cls(role=message.role, text=message.text)


class ConversationDetail(ConversationOut):
    messages: list[MessageOut]
    history_available: bool


class NewConversation(ApiModel):
    agent_id: str = Field(min_length=1, max_length=256)


class NewMessage(ApiModel):
    text: str = Field(min_length=1)


class TurnOut(ApiModel):
    conversation_id: str
    task_id: str | None
    state: str
    pending: bool
    messages: list[MessageOut]

    @classmethod
    def of(cls, conversation_id: str, turn: AgentTurn) -> TurnOut:
        return cls(
            conversation_id=conversation_id,
            task_id=turn.task_id,
            state=turn.state,
            pending=turn.pending,
            messages=[MessageOut.of(m) for m in turn.messages if m.role == "agent"],
        )
