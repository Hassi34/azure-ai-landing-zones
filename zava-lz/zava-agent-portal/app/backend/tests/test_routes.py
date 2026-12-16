"""End-to-end behaviour of the API with fake Entra, API Center and agent."""

from __future__ import annotations

from fastapi.testclient import TestClient

from portal_api.main import create_app

from .conftest import GATEWAY_APP_ID_URI, KEY, World, build_world, user_token


def start(world: World, agent_id: str = "ska-assistant-agent", oid: str = "user-1") -> str:
    response = world.client.post("/api/conversations", json={"agentId": agent_id}, headers=world.auth(oid))
    assert response.status_code == 201, response.text
    return response.json()["id"]


def test_health_needs_no_token(world: World) -> None:
    assert world.client.get("/healthz").json() == {"status": "ok"}


def test_api_requires_a_valid_user_token(world: World) -> None:
    assert world.client.get("/api/agents").status_code == 401
    bad = {"X-Portal-Authorization": f"Bearer {user_token(scp='other')}"}
    response = world.client.get("/api/agents", headers=bad)
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_authorization_header_works_when_the_portal_header_is_absent(world: World) -> None:
    response = world.client.get("/api/agents", headers={"Authorization": f"Bearer {user_token()}"})
    assert response.status_code == 200


def test_agents_are_filtered_by_the_users_gateway_roles(world: World) -> None:
    response = world.client.get("/api/agents", headers=world.auth())
    assert response.status_code == 200
    assert response.json() == [
        {"id": "ska-assistant-agent", "name": "Staff knowledge assistant", "description": "ska-assistant-agent summary"}
    ]
    # The OBO request asked for the gateway's audience with the user's own token.
    call = world.obo.calls[-1]
    assert call["scopes"] == [f"{GATEWAY_APP_ID_URI}/.default"]


def test_a_user_with_more_roles_sees_more_agents(world: World) -> None:
    world.obo.roles = ["Agent.Invoke", "Agent.Pharmacy"]
    names = [agent["id"] for agent in world.client.get("/api/agents", headers=world.auth()).json()]
    assert names == ["pharmacy-agent", "ska-assistant-agent"]


def test_a_conversation_with_an_agent_the_user_cant_see_is_refused(world: World) -> None:
    response = world.client.post("/api/conversations", json={"agentId": "pharmacy-agent"}, headers=world.auth())
    assert response.status_code == 404


def test_send_message_returns_the_agents_answer_and_stores_no_text(world: World) -> None:
    conversation_id = start(world)
    response = world.client.post(f"/api/conversations/{conversation_id}/messages", json={"text": "Visiting hours?"}, headers=world.auth())
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["pending"] is False
    assert body["state"] == "TASK_STATE_COMPLETED"
    assert body["messages"] == [{"role": "agent", "text": "Here is the answer."}]

    request = world.agent.requests[-1]
    assert request["method"] == "SendMessage"
    assert request["params"]["message"]["parts"] == [{"text": "Visiting hours?"}]
    assert request["params"]["message"]["role"] == "ROLE_USER"
    assert request["params"]["configuration"]["returnImmediately"] is True
    headers = world.agent.headers[-1]
    assert headers["api-key"] == KEY
    assert headers["A2A-Version"] == "1.0"
    assert headers["Authorization"].startswith("Bearer ")

    stored = world.store._items[("user-1", conversation_id)]
    assert stored.context_id == "ctx-1"
    assert stored.message_count == 1
    assert "Visiting hours?" not in stored.model_dump_json()
    assert "Here is the answer." not in stored.model_dump_json()


def test_the_next_message_continues_the_agents_context(world: World) -> None:
    conversation_id = start(world)
    world.client.post(f"/api/conversations/{conversation_id}/messages", json={"text": "one"}, headers=world.auth())
    world.client.post(f"/api/conversations/{conversation_id}/messages", json={"text": "two"}, headers=world.auth())
    second = world.agent.requests[-1]["params"]["message"]
    assert second["contextId"] == "ctx-1"
    assert "taskId" not in second  # the first task completed, so a new task starts in the same context


def test_input_required_continues_the_same_task(world: World) -> None:
    world.agent.state_after_send = "TASK_STATE_INPUT_REQUIRED"
    conversation_id = start(world)
    first = world.client.post(f"/api/conversations/{conversation_id}/messages", json={"text": "Book a room"}, headers=world.auth()).json()
    assert first["state"] == "TASK_STATE_INPUT_REQUIRED"
    assert first["pending"] is False
    assert first["messages"] == [{"role": "agent", "text": "Which ward?"}]
    world.agent.state_after_send = "TASK_STATE_COMPLETED"
    world.client.post(f"/api/conversations/{conversation_id}/messages", json={"text": "Ward 3"}, headers=world.auth())
    assert world.agent.requests[-1]["params"]["message"]["taskId"] == first["taskId"]


def test_a_slow_agent_returns_a_task_the_spa_polls() -> None:
    factory, world = build_world(agent_wait_seconds=0.0)
    with TestClient(create_app(factory)) as client:
        world.client = client
        world.agent.state_after_send = "TASK_STATE_WORKING"
        world.agent.polls_until_done = 1
        conversation_id = start(world)
        turn = client.post(f"/api/conversations/{conversation_id}/messages", json={"text": "Long question"}, headers=world.auth()).json()
        assert turn["pending"] is True
        assert turn["messages"] == []
        assert world.store._items[("user-1", conversation_id)].task_state == "TASK_STATE_WORKING"

        polled = client.get(f"/api/conversations/{conversation_id}/tasks/{turn['taskId']}", headers=world.auth()).json()
        assert polled["pending"] is False
        assert polled["messages"] == [{"role": "agent", "text": "Here is the answer."}]
        assert world.store._items[("user-1", conversation_id)].task_state == "TASK_STATE_COMPLETED"
        assert client.get(f"/api/conversations/{conversation_id}/tasks/other-task", headers=world.auth()).status_code == 404


def test_the_backend_waits_briefly_for_a_quick_task(world: World) -> None:
    world.agent.state_after_send = "TASK_STATE_WORKING"
    world.agent.polls_until_done = 1
    conversation_id = start(world)
    turn = world.client.post(f"/api/conversations/{conversation_id}/messages", json={"text": "q"}, headers=world.auth()).json()
    assert turn["pending"] is False
    assert [r["method"] for r in world.agent.requests] == ["SendMessage", "GetTask"]


def test_a_direct_message_answer_is_a_completed_turn(world: World) -> None:
    world.agent.as_message = True
    conversation_id = start(world)
    turn = world.client.post(f"/api/conversations/{conversation_id}/messages", json={"text": "hi"}, headers=world.auth()).json()
    assert turn == {
        "conversationId": conversation_id,
        "taskId": None,
        "state": "TASK_STATE_COMPLETED",
        "pending": False,
        "messages": [{"role": "agent", "text": "Here is the answer."}],
    }


def test_users_only_see_their_own_conversations(world: World) -> None:
    conversation_id = start(world, oid="user-1")
    assert world.client.get(f"/api/conversations/{conversation_id}", headers=world.auth("user-2")).status_code == 404
    assert (
        world.client.post(f"/api/conversations/{conversation_id}/messages", json={"text": "x"}, headers=world.auth("user-2")).status_code
        == 404
    )
    assert world.client.delete(f"/api/conversations/{conversation_id}", headers=world.auth("user-2")).status_code == 404
    assert world.client.get("/api/conversations", headers=world.auth("user-2")).json() == []
    mine = world.client.get("/api/conversations", headers=world.auth("user-1")).json()
    assert [c["id"] for c in mine] == [conversation_id]
    assert mine[0]["agentName"] == "Staff knowledge assistant"


def test_history_comes_from_the_agent(world: World) -> None:
    conversation_id = start(world)
    detail = world.client.get(f"/api/conversations/{conversation_id}", headers=world.auth()).json()
    assert detail["messages"] == [] and detail["historyAvailable"] is True  # nothing sent yet

    world.client.post(f"/api/conversations/{conversation_id}/messages", json={"text": "Visiting hours?"}, headers=world.auth())
    detail = world.client.get(f"/api/conversations/{conversation_id}", headers=world.auth()).json()
    assert detail["historyAvailable"] is True
    assert detail["messages"] == [
        {"role": "user", "text": "Visiting hours?"},
        {"role": "agent", "text": "Here is the answer."},
    ]
    assert world.agent.requests[-1]["method"] == "ListTasks"
    assert world.agent.requests[-1]["params"]["contextId"] == "ctx-1"


def test_history_is_marked_unavailable_when_the_agent_cant_list_tasks(world: World) -> None:
    conversation_id = start(world)
    world.client.post(f"/api/conversations/{conversation_id}/messages", json={"text": "q"}, headers=world.auth())
    world.agent.list_tasks_error = {"code": -32601, "message": "Method not found"}
    detail = world.client.get(f"/api/conversations/{conversation_id}", headers=world.auth())
    assert detail.status_code == 200
    assert detail.json()["historyAvailable"] is False


def test_delete_removes_the_index_entry(world: World) -> None:
    conversation_id = start(world)
    assert world.client.delete(f"/api/conversations/{conversation_id}", headers=world.auth()).status_code == 204
    assert world.client.get(f"/api/conversations/{conversation_id}", headers=world.auth()).status_code == 404


def test_gateway_refusals_map_to_clear_errors(world: World) -> None:
    conversation_id = start(world)
    send = lambda: world.client.post(f"/api/conversations/{conversation_id}/messages", json={"text": "q"}, headers=world.auth())  # noqa: E731
    world.agent.http_status = 403
    assert send().status_code == 403
    world.agent.http_status = 429
    assert send().status_code == 429
    world.agent.http_status = 401
    assert send().status_code == 502
    world.agent.http_status = 200
    world.agent.rpc_error = {"code": -32603, "message": "Internal error"}
    assert send().status_code == 502


def test_obo_interaction_required_asks_the_spa_to_sign_in_again(world: World) -> None:
    world.obo.error = "invalid_grant"
    response = world.client.get("/api/agents", headers=world.auth())
    assert response.status_code == 401
    assert "AADSTS" not in response.text
    world.obo.error = "temporarily_unavailable"
    assert world.client.get("/api/agents", headers=world.auth()).status_code == 502


def test_catalogue_outage_is_503(world: World) -> None:
    world.apic.status = 403
    assert world.client.get("/api/agents", headers=world.auth()).status_code == 503


def test_messages_are_length_limited(world: World) -> None:
    conversation_id = start(world)
    too_long = "x" * (world.settings.max_message_chars + 1)
    response = world.client.post(f"/api/conversations/{conversation_id}/messages", json={"text": too_long}, headers=world.auth())
    assert response.status_code == 422
    assert world.client.post(f"/api/conversations/{conversation_id}/messages", json={"text": ""}, headers=world.auth()).status_code == 422


def test_no_interactive_docs_on_the_public_endpoint(world: World) -> None:
    for path in ("/docs", "/redoc", "/openapi.json"):
        assert world.client.get(path).status_code == 404
