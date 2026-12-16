"""Portal API. Every route is under /api: Static Web Apps proxies exactly that prefix to the linked backend
(portal ADR-0101). Message text is passed through to the agent and never logged or stored.
"""

from __future__ import annotations

import asyncio
import time
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status

from .a2a import A2AError, AgentTurn, CallerCredentials
from .auth import AuthError, User, bearer_token
from .catalogue import Agent, CatalogueError
from .conversations import Conversation, utc_now
from .gateway_key import GatewayKeyError
from .models import AgentOut, ConversationDetail, ConversationOut, MessageOut, NewConversation, NewMessage, TurnOut
from .obo import GatewayToken, OboError
from .services import Services

router = APIRouter(prefix="/api")


def get_services(request: Request) -> Services:
    return request.app.state.services


ServicesDep = Annotated[Services, Depends(get_services)]


async def current_user(request: Request, services: ServicesDep) -> User:
    header = request.headers.get(services.settings.user_token_header) or request.headers.get("Authorization")
    try:
        return await services.tokens.validate(bearer_token(header))
    except AuthError as error:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail=str(error), headers={"WWW-Authenticate": "Bearer"}) from error


UserDep = Annotated[User, Depends(current_user)]


async def gateway_token(services: Services, user: User) -> GatewayToken:
    try:
        return await services.gateway_tokens.token_for(user)
    except OboError as error:
        if error.interaction_required:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="sign in again to use the agents") from error
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail="could not get a gateway token") from error


async def caller(services: Services, token: GatewayToken) -> CallerCredentials:
    try:
        key = await services.gateway_keys.key()
    except GatewayKeyError as error:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, detail="gateway key unavailable") from error
    return CallerCredentials(gateway_token=token.access_token, subscription_key=key)


async def visible_agents(services: Services, roles: tuple[str, ...]) -> list[Agent]:
    try:
        return await services.catalogue.visible_to(roles)
    except CatalogueError as error:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, detail="agent catalogue unavailable") from error


async def allowed_agent(services: Services, agent_id: str, roles: tuple[str, ...]) -> Agent:
    for agent in await visible_agents(services, roles):
        if agent.id == agent_id:
            return agent
    raise HTTPException(status.HTTP_404_NOT_FOUND, detail="agent not found")


async def own_conversation(services: Services, user: User, conversation_id: str) -> Conversation:
    conversation = await services.conversations.get(user.object_id, conversation_id)
    if conversation is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="conversation not found")
    return conversation


def agent_failure(services: Services, error: A2AError) -> HTTPException:
    if error.status == 401:
        services.gateway_keys.invalidate()  # a rotated key is read again on the next call
        return HTTPException(status.HTTP_502_BAD_GATEWAY, detail="the gateway rejected the portal's credentials")
    if error.status == 403:
        return HTTPException(status.HTTP_403_FORBIDDEN, detail="the gateway denied access to this agent")
    if error.status == 429:
        return HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, detail="the agent's call limit was reached")
    if error.status == 504:
        return HTTPException(status.HTTP_504_GATEWAY_TIMEOUT, detail="the agent did not answer in time")
    return HTTPException(status.HTTP_502_BAD_GATEWAY, detail="the agent call failed")


async def record(services: Services, conversation: Conversation, turn: AgentTurn, *, sent: bool) -> None:
    conversation.context_id = turn.context_id or conversation.context_id
    conversation.task_id = turn.task_id or conversation.task_id
    conversation.task_state = turn.state
    if sent:
        conversation.message_count += 1
    conversation.updated_at = utc_now()
    await services.conversations.save(conversation)


@router.get("/agents", response_model=list[AgentOut], response_model_by_alias=True)
async def list_agents(services: ServicesDep, user: UserDep) -> list[AgentOut]:
    token = await gateway_token(services, user)
    return [AgentOut.of(agent) for agent in await visible_agents(services, token.roles)]


@router.get("/conversations", response_model=list[ConversationOut], response_model_by_alias=True)
async def list_conversations(services: ServicesDep, user: UserDep) -> list[ConversationOut]:
    return [ConversationOut.of(c) for c in await services.conversations.list(user.object_id)]


@router.post("/conversations", response_model=ConversationOut, response_model_by_alias=True, status_code=status.HTTP_201_CREATED)
async def create_conversation(body: NewConversation, services: ServicesDep, user: UserDep) -> ConversationOut:
    token = await gateway_token(services, user)
    agent = await allowed_agent(services, body.agent_id, token.roles)
    conversation = Conversation(user_id=user.object_id, agent_id=agent.id, agent_name=agent.name)
    await services.conversations.create(conversation)
    return ConversationOut.of(conversation)


@router.get("/conversations/{conversation_id}", response_model=ConversationDetail, response_model_by_alias=True)
async def get_conversation(conversation_id: str, services: ServicesDep, user: UserDep) -> ConversationDetail:
    conversation = await own_conversation(services, user, conversation_id)
    messages: list[MessageOut] = []
    available = conversation.context_id is None  # nothing sent yet: an empty transcript is complete
    if conversation.context_id:
        # The transcript lives with the agent; a missing agent or an agent without ListTasks only means
        # the earlier messages can't be shown.
        try:
            token = await gateway_token(services, user)
            agent = await allowed_agent(services, conversation.agent_id, token.roles)
            history = await services.a2a.history(agent.endpoint, await caller(services, token), conversation.context_id)
            messages = [MessageOut.of(m) for m in history]
            available = True
        except (HTTPException, A2AError):
            available = False
    base = ConversationOut.of(conversation)
    return ConversationDetail(**base.model_dump(), messages=messages, history_available=available)


@router.delete("/conversations/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_conversation(conversation_id: str, services: ServicesDep, user: UserDep) -> Response:
    if not await services.conversations.delete(user.object_id, conversation_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="conversation not found")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/conversations/{conversation_id}/messages", response_model=TurnOut, response_model_by_alias=True)
async def send_message(conversation_id: str, body: NewMessage, services: ServicesDep, user: UserDep) -> TurnOut:
    settings = services.settings
    if len(body.text) > settings.max_message_chars:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, detail=f"messages are limited to {settings.max_message_chars} characters"
        )
    started = time.monotonic()
    conversation = await own_conversation(services, user, conversation_id)
    token = await gateway_token(services, user)
    agent = await allowed_agent(services, conversation.agent_id, token.roles)
    credentials = await caller(services, token)

    # Continue the agent's task only while it waits for input; otherwise start a new task in the context.
    continue_task = conversation.task_id if conversation.task_state in {"TASK_STATE_INPUT_REQUIRED", "TASK_STATE_AUTH_REQUIRED"} else None
    try:
        turn = await services.a2a.send_message(
            agent.endpoint,
            credentials,
            body.text,
            context_id=conversation.context_id,
            task_id=continue_task,
            return_immediately=settings.a2a_return_immediately,
        )
        # Wait a little for a quick answer; a longer task is polled by the SPA (portal ADR-0102).
        while (
            turn.pending
            and turn.task_id
            and time.monotonic() - started + settings.agent_poll_interval_seconds < settings.agent_wait_seconds
        ):
            await asyncio.sleep(settings.agent_poll_interval_seconds)
            turn = await services.a2a.get_task(agent.endpoint, credentials, turn.task_id)
    except A2AError as error:
        raise agent_failure(services, error) from error

    await record(services, conversation, turn, sent=True)
    return TurnOut.of(conversation.id, turn)


@router.get("/conversations/{conversation_id}/tasks/{task_id}", response_model=TurnOut, response_model_by_alias=True)
async def get_task(conversation_id: str, task_id: str, services: ServicesDep, user: UserDep) -> TurnOut:
    conversation = await own_conversation(services, user, conversation_id)
    if conversation.task_id != task_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="task not found")
    token = await gateway_token(services, user)
    agent = await allowed_agent(services, conversation.agent_id, token.roles)
    try:
        turn = await services.a2a.get_task(agent.endpoint, await caller(services, token), task_id)
    except A2AError as error:
        raise agent_failure(services, error) from error
    if turn.state != conversation.task_state:
        await record(services, conversation, turn, sent=False)
    return TurnOut.of(conversation.id, turn)
