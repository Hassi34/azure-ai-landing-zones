"""Minimal A2A v1.0 JSON-RPC client for agents published on the AI gateway (portal ADR-0102).

Methods used: SendMessage (with `returnImmediately`, so a slow agent returns a task to poll instead of
holding the request past Static Web Apps' 45-second proxy limit), GetTask, and ListTasks to rebuild a
conversation's transcript from the agent (the portal stores no message content, portal ADR-0106).
Every request carries the user's on-behalf-of token, the contract key (`api-key`) and `A2A-Version`.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Any

import httpx

TERMINAL_STATES = {"TASK_STATE_COMPLETED", "TASK_STATE_FAILED", "TASK_STATE_CANCELED", "TASK_STATE_REJECTED"}
INTERRUPTED_STATES = {"TASK_STATE_INPUT_REQUIRED", "TASK_STATE_AUTH_REQUIRED"}
# A direct Message answer has no task; the portal records it as completed.
MESSAGE_STATE = "TASK_STATE_COMPLETED"

METHOD_NOT_FOUND = -32601
UNSUPPORTED_OPERATION = -32004


class A2AError(Exception):
    def __init__(self, message: str, *, code: int | None = None, status: int | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.status = status


@dataclass(frozen=True)
class ChatMessage:
    role: str  # "user" | "agent"
    text: str
    id: str = ""


@dataclass(frozen=True)
class AgentTurn:
    task_id: str | None
    context_id: str | None
    state: str
    messages: tuple[ChatMessage, ...] = field(default_factory=tuple)
    timestamp: str = ""

    @property
    def done(self) -> bool:
        return self.state in TERMINAL_STATES

    @property
    def needs_input(self) -> bool:
        return self.state in INTERRUPTED_STATES

    @property
    def pending(self) -> bool:
        return not self.done and not self.needs_input


@dataclass(frozen=True)
class CallerCredentials:
    gateway_token: str
    subscription_key: str


def _texts(parts: Any) -> str:
    if not isinstance(parts, list):
        return ""
    return "\n".join(str(part["text"]) for part in parts if isinstance(part, dict) and "text" in part).strip()


def _role(value: Any) -> str:
    return "user" if str(value).upper() in {"ROLE_USER", "USER"} else "agent"


def _message(raw: dict[str, Any]) -> ChatMessage | None:
    text = _texts(raw.get("parts"))
    if not text:
        return None
    return ChatMessage(role=_role(raw.get("role")), text=text, id=str(raw.get("messageId", "")))


def parse_task(task: dict[str, Any], *, include_history: bool = False) -> AgentTurn:
    status = task.get("status") or {}
    messages: list[ChatMessage] = []
    seen: set[str] = set()

    def add(message: ChatMessage | None) -> None:
        if message is None or (message.id and message.id in seen):
            return
        if message.id:
            seen.add(message.id)
        messages.append(message)

    if include_history:
        for raw in task.get("history") or []:
            if isinstance(raw, dict):
                add(_message(raw))
    if isinstance(status.get("message"), dict):
        add(_message(status["message"]))
    for artifact in task.get("artifacts") or []:
        if isinstance(artifact, dict):
            text = _texts(artifact.get("parts"))
            if text:
                add(ChatMessage(role="agent", text=text, id=str(artifact.get("artifactId", ""))))

    return AgentTurn(
        task_id=str(task["id"]) if task.get("id") else None,
        context_id=str(task["contextId"]) if task.get("contextId") else None,
        state=str(status.get("state", "TASK_STATE_UNSPECIFIED")),
        messages=tuple(messages),
        timestamp=str(status.get("timestamp", "")),
    )


def parse_send_result(result: dict[str, Any]) -> AgentTurn:
    if isinstance(result.get("task"), dict):
        return parse_task(result["task"])
    if isinstance(result.get("message"), dict):
        raw = result["message"]
        message = _message(raw)
        return AgentTurn(
            task_id=str(raw["taskId"]) if raw.get("taskId") else None,
            context_id=str(raw["contextId"]) if raw.get("contextId") else None,
            state=MESSAGE_STATE,
            messages=(message,) if message else (),
        )
    raise A2AError("SendMessage returned neither a task nor a message")


class A2AClient:
    def __init__(self, http: httpx.AsyncClient, *, version: str = "1.0", timeout: float = 40.0) -> None:
        self._http = http
        self._version = version
        self._timeout = timeout

    async def _call(self, endpoint: str, caller: CallerCredentials, method: str, params: dict[str, Any]) -> dict[str, Any]:
        request = {"jsonrpc": "2.0", "id": str(uuid.uuid4()), "method": method, "params": params}
        headers = {
            "Authorization": f"Bearer {caller.gateway_token}",
            "api-key": caller.subscription_key,
            "A2A-Version": self._version,
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        try:
            response = await self._http.post(endpoint, json=request, headers=headers, timeout=self._timeout)
        except httpx.TimeoutException as error:
            raise A2AError("the agent did not answer in time", status=504) from error
        except httpx.HTTPError as error:
            raise A2AError(f"agent request failed: {type(error).__name__}", status=502) from error

        if response.status_code != 200:
            raise A2AError(f"the gateway answered HTTP {response.status_code}", status=response.status_code)
        try:
            body = response.json()
        except ValueError as error:
            raise A2AError("the agent answered with invalid JSON", status=502) from error
        if not isinstance(body, dict):
            raise A2AError("the agent answered with an invalid JSON-RPC response", status=502)
        if isinstance(body.get("error"), dict):
            error = body["error"]
            raise A2AError(f"agent error {error.get('code')}: {error.get('message', '')}", code=error.get("code"))
        result = body.get("result")
        if not isinstance(result, dict):
            raise A2AError("the agent answered without a result", status=502)
        return result

    async def send_message(
        self,
        endpoint: str,
        caller: CallerCredentials,
        text: str,
        *,
        context_id: str | None = None,
        task_id: str | None = None,
        return_immediately: bool = True,
    ) -> AgentTurn:
        message: dict[str, Any] = {
            "messageId": str(uuid.uuid4()),
            "role": "ROLE_USER",
            "parts": [{"text": text}],
        }
        if context_id:
            message["contextId"] = context_id
        if task_id:
            message["taskId"] = task_id
        params = {
            "message": message,
            "configuration": {"acceptedOutputModes": ["text/plain", "text/markdown"], "returnImmediately": return_immediately},
        }
        return parse_send_result(await self._call(endpoint, caller, "SendMessage", params))

    async def get_task(self, endpoint: str, caller: CallerCredentials, task_id: str) -> AgentTurn:
        result = await self._call(endpoint, caller, "GetTask", {"id": task_id, "historyLength": 0})
        task = result.get("task") if isinstance(result.get("task"), dict) else result
        return parse_task(task)

    async def history(self, endpoint: str, caller: CallerCredentials, context_id: str, *, limit: int = 50) -> list[ChatMessage]:
        """Messages of every task in a context, oldest first (ListTasks; agents may not support it)."""
        result = await self._call(
            endpoint,
            caller,
            "ListTasks",
            {"contextId": context_id, "pageSize": limit, "historyLength": limit, "includeArtifacts": True},
        )
        tasks = [task for task in result.get("tasks") or [] if isinstance(task, dict)]
        turns = sorted((parse_task(task, include_history=True) for task in tasks), key=lambda turn: turn.timestamp)
        return [message for turn in turns for message in turn.messages]
