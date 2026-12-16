# ADR-0106: Conversation index holds metadata only; transcripts stay with the agent

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-agent-portal — data |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [portal ADR-0009: Cosmos DB serverless for the portal's conversation index](ADR-0009-cosmos-db-serverless-for-the-portal-s-conversation-index.md)<br>[ai-platform ADR-0010: Keep anonymised prompt, response and tool-call traces for 30 days](../../../zava-ai-platform/docs/adr/ADR-0010-keep-anonymised-prompt-response-and-tool-call-traces-for-30.md) |

## Context and problem statement

portal ADR-0009 stores a per-user index of conversations in Cosmos DB. Conversations may contain PHI; every
copy of message text is another place to protect, retain and delete.

## Considered options

- **Index only: agent, A2A context and task IDs, state, counts, times** (chosen)
- **Index plus full transcripts**
- **Index plus a title made from the first message**

## Decision outcome

Chosen option: **Index only: agent, A2A context and task IDs, state, counts, times**.

- One item per conversation: `id`, `userId` (Entra object ID, partition key), `agentId`, `agentName`,
  `contextId`, `taskId`, `taskState`, `messageCount`, `createdAt`, `updatedAt`. No message text, no title.
- Opening a conversation rebuilds the transcript from the agent with A2A `ListTasks` for its `contextId`; if the
  agent can't list tasks the page says earlier messages are kept by the agent.
- Deleting removes the index entry only; the agent keeps its own records under its retention rules.
- The backend never logs message text; telemetry carries URLs, status codes and durations.

### Consequences

- Good: The portal's store holds no PHI content.
- Good: Retention and access to content stay with the agent's landing zone.
- Bad: History depends on each agent implementing `ListTasks`.
- Bad: The history list shows agent and dates, not topics.
