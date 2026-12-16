# ADR-0010: React + TypeScript SPA with a Python FastAPI backend

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-agent-portal — agent portal |
| Decided by | Zava owner (planning session) |
| Resolves | OD-39 (open decisions in docs/architecture.md) |

## Context and problem statement

Front-end framework and backend language for the portal.

## Considered options

- **React + TS, Python API** (chosen)
- **React + TS, .NET API**
- **Angular, Node API**

## Decision outcome

Chosen option: **React + TS, Python API**.

The SPA is React (Vite, TypeScript) with MSAL for Entra sign-in. The backend is Python FastAPI, matching the Foundry and Agent Framework SDKs.

### Consequences

- Good: Same language as the agent SDKs.
- Bad: Hospital IT may be a .NET shop.
