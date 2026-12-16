"""Per-user conversation index (portal ADR-0009, ADR-0106, ADR-0107).

One Cosmos DB item per conversation in container `conversations`, partition key `/userId` (the user's Entra
object ID), so a user's list is a single-partition query and no request can reach another user's items.
The index holds metadata only — agent, A2A context and task IDs, state, counts and times — never message
text: the transcript stays with the agent in its own landing zone.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any, Protocol

from azure.core.credentials_async import AsyncTokenCredential
from azure.cosmos import exceptions as cosmos_exceptions
from azure.cosmos.aio import CosmosClient
from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


def utc_now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


class Conversation(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, extra="ignore")

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    agent_id: str
    agent_name: str
    context_id: str | None = None
    task_id: str | None = None
    task_state: str | None = None
    message_count: int = 0
    created_at: str = Field(default_factory=utc_now)
    updated_at: str = Field(default_factory=utc_now)

    def to_item(self) -> dict[str, Any]:
        return self.model_dump(by_alias=True)


class ConversationStore(Protocol):
    async def create(self, conversation: Conversation) -> Conversation: ...
    async def get(self, user_id: str, conversation_id: str) -> Conversation | None: ...
    async def list(self, user_id: str, limit: int = 50) -> list[Conversation]: ...
    async def save(self, conversation: Conversation) -> Conversation: ...
    async def delete(self, user_id: str, conversation_id: str) -> bool: ...
    async def close(self) -> None: ...


class InMemoryConversationStore:
    """For tests and local runs (PORTAL_CONVERSATION_STORE=memory)."""

    def __init__(self) -> None:
        self._items: dict[tuple[str, str], Conversation] = {}

    async def create(self, conversation: Conversation) -> Conversation:
        self._items[(conversation.user_id, conversation.id)] = conversation
        return conversation

    async def get(self, user_id: str, conversation_id: str) -> Conversation | None:
        return self._items.get((user_id, conversation_id))

    async def list(self, user_id: str, limit: int = 50) -> list[Conversation]:
        mine = [c for (owner, _), c in self._items.items() if owner == user_id]
        return sorted(mine, key=lambda c: c.updated_at, reverse=True)[:limit]

    async def save(self, conversation: Conversation) -> Conversation:
        return await self.create(conversation)

    async def delete(self, user_id: str, conversation_id: str) -> bool:
        return self._items.pop((user_id, conversation_id), None) is not None

    async def close(self) -> None:
        return None


class CosmosConversationStore:
    """Cosmos DB for NoSQL with Entra auth (local auth is off; Cosmos DB Built-in Data Contributor)."""

    def __init__(self, endpoint: str, credential: AsyncTokenCredential, database: str, container: str) -> None:
        self._client = CosmosClient(endpoint, credential=credential)
        self._container = self._client.get_database_client(database).get_container_client(container)

    async def create(self, conversation: Conversation) -> Conversation:
        await self._container.create_item(conversation.to_item())
        return conversation

    async def get(self, user_id: str, conversation_id: str) -> Conversation | None:
        try:
            item = await self._container.read_item(conversation_id, partition_key=user_id)
        except cosmos_exceptions.CosmosResourceNotFoundError:
            return None
        return Conversation.model_validate(item)

    async def list(self, user_id: str, limit: int = 50) -> list[Conversation]:
        query = "SELECT * FROM c WHERE c.userId = @userId ORDER BY c.updatedAt DESC OFFSET 0 LIMIT @limit"
        items = self._container.query_items(
            query,
            parameters=[{"name": "@userId", "value": user_id}, {"name": "@limit", "value": limit}],
            partition_key=user_id,
        )
        return [Conversation.model_validate(item) async for item in items]

    async def save(self, conversation: Conversation) -> Conversation:
        await self._container.upsert_item(conversation.to_item())
        return conversation

    async def delete(self, user_id: str, conversation_id: str) -> bool:
        try:
            await self._container.delete_item(conversation_id, partition_key=user_id)
        except cosmos_exceptions.CosmosResourceNotFoundError:
            return False
        return True

    async def close(self) -> None:
        await self._client.close()
