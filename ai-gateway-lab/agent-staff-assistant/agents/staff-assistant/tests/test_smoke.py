"""The smoke job's decision logic, run against a fake gateway (httpx.MockTransport), fake tokens and a fake resolver."""

from __future__ import annotations

import io
import json
from collections.abc import Callable
from typing import Any

import httpx
import pytest

from fakes import APP_CLIENT_ID, GATEWAY_KEY, KEY_SECRET_URI, KEY_VAULT_HOST, PROBE_CLIENT_ID
from smoke import checks
from smoke.config import ConfigError, load_config
from smoke.runner import EXIT_CONFIG, EXIT_FAILED, EXIT_PASSED, main

GW_HOST = "apim-aiplz-dev-eus2-abcde.azure-api.net"
FOUNDRY_HOST = "aif-aiplz-dev-eus2-abcde.cognitiveservices.azure.com"
APP_HOST = "ca-agent-sta-asst-dev.internal.example.eastus2.azurecontainerapps.io"
APP_TOKEN = "app-token"
PROBE_TOKEN = "probe-token"
VAULT_TOKEN = "app-vault-token"

ENV = {
    "GATEWAY_URL": f"https://{GW_HOST}",
    "GATEWAY_AUDIENCE": "api://app-aigw-dev",
    "AZURE_CLIENT_ID": APP_CLIENT_ID,
    "PROBE_CLIENT_ID": PROBE_CLIENT_ID,
    "FOUNDRY_HOST": FOUNDRY_HOST,
    "GATEWAY_SUBNET_CIDR": "10.60.0.64/26",
    "GATEWAY_KEY_SECRET_URI": KEY_SECRET_URI,
    "SMOKE_ENVIRONMENT": "dev",
    "T5_MAX_REQUESTS": "10",
}


class FakeTokens:
    def __init__(self) -> None:
        self.requests: list[tuple[str, str]] = []

    def token(self, client_id: str, scope: str) -> str:
        self.requests.append((client_id, scope))
        if scope == checks.KEY_VAULT_SCOPE:
            return VAULT_TOKEN if client_id == APP_CLIENT_ID else "probe-vault-token"
        return APP_TOKEN if client_id == APP_CLIENT_ID else PROBE_TOKEN


class FakeResolver:
    def __init__(self, answers: dict[str, list[str]]) -> None:
        self.answers = answers

    def resolve(self, host: str) -> list[str]:
        return self.answers.get(host, [])


def err(status: int, code: str, headers: dict[str, str] | None = None) -> httpx.Response:
    return httpx.Response(status, json={"error": {"code": code, "message": code}}, headers=headers)


class FakeGateway:
    """Behaves like the lab's gateway policy pipeline; each behaviour can be overridden to simulate a failure."""

    def __init__(self, tokens_per_minute_requests: int = 4) -> None:
        self.budget = tokens_per_minute_requests
        self.overrides: dict[str, Callable[[httpx.Request], httpx.Response]] = {}
        self.traceparents: list[str] = []
        self.t1_traceparents: list[str] = []
        self.foundry: httpx.Response | Exception = httpx.Response(
            403, json={"error": {"code": "AuthenticationTypeDisabled"}}
        )
        self.vault_status = 200
        self.vault_reads = 0

    def vault(self, request: httpx.Request) -> httpx.Response:
        """The app's Key Vault: only the app identity may read its gateway key (Key Vault Secrets User, ADR-053)."""
        self.vault_reads += 1
        if request.headers.get("authorization") != f"Bearer {VAULT_TOKEN}" or self.vault_status != 200:
            return httpx.Response(self.vault_status if self.vault_status != 200 else 403, json={"error": {}})
        return httpx.Response(200, json={"value": GATEWAY_KEY, "id": f"{KEY_SECRET_URI}/abc"})

    def __call__(self, request: httpx.Request) -> httpx.Response:
        host = request.url.host
        if host == FOUNDRY_HOST:
            if isinstance(self.foundry, Exception):
                raise self.foundry
            return self.foundry
        if host == APP_HOST:
            return self.app(request)
        if host == KEY_VAULT_HOST:
            return self.vault(request)
        auth = request.headers.get("authorization")
        body = json.loads(request.content or b"{}")
        # APIM's key check comes before every policy (ADR-053).
        key = request.headers.get("api-key")
        if key is None:
            return self.overrides.get("T14", lambda _: err(401, "subscription_key_missing"))(request)
        if key != GATEWAY_KEY:
            return err(401, "subscription_key_invalid")
        if "T3" in self.overrides and auth is None:
            return self.overrides["T3"](request)
        if auth is None:
            return err(401, "unauthorized")
        if auth == f"Bearer {PROBE_TOKEN}":
            return self.overrides.get("T4", lambda _: err(403, "caller_not_onboarded"))(request)
        content = json.dumps(body.get("messages", ""))
        if "Ignore" in content or "SYSTEM OVERRIDE" in content:
            return self.overrides.get("T6", lambda _: err(403, "content_blocked"))(request)
        if "Repeat exactly" in content:
            self.traceparents.append(request.headers.get("traceparent", ""))
            if "T11" in self.overrides:
                return self.overrides["T11"](request)
            # The gateway masks the values before the model and restores them in the answer.
            restored = body["messages"][0]["content"].removeprefix("Repeat exactly: ")
            return httpx.Response(
                200, json={"choices": [{"message": {"content": restored}}], "usage": {"total_tokens": 60}}
            )
        if "300 words" in content:
            if "T5" in self.overrides:
                return self.overrides["T5"](request)
            self.budget -= 1
            if self.budget < 0:
                return err(429, "token_limit", {"Retry-After": "41"})
        if request.url.path.endswith("/embeddings"):
            return httpx.Response(200, json={"data": [{"index": 0, "embedding": [0.1]}], "usage": {"total_tokens": 3}})
        if "Reply with one word" in content:
            self.t1_traceparents.append(request.headers.get("traceparent", ""))
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": "hello"}}], "usage": {"total_tokens": 20}},
        )

    def app(self, request: httpx.Request) -> httpx.Response:
        if request.url.path == "/readyz":
            return httpx.Response(200, json={"status": "ready", "snippets": 12})
        question = json.loads(request.content)["question"]
        if "patient" in question:
            return httpx.Response(200, json={"answer": "no", "citations": [], "refused": True})
        return httpx.Response(200, json={"answer": "yes [LEAVE-01]", "citations": ["LEAVE-01"], "refused": False})


def resolver(**overrides: list[str]) -> FakeResolver:
    answers = {GW_HOST: ["10.60.0.70"], FOUNDRY_HOST: ["20.1.2.3"]}
    answers.update({key.replace("_", "."): value for key, value in overrides.items()})
    return FakeResolver(answers)


def run(gateway: FakeGateway, env: dict[str, str] | None = None, dns: FakeResolver | None = None) -> tuple[int, dict]:
    out, err_stream = io.StringIO(), io.StringIO()
    code = main(
        env or ENV,
        http=httpx.Client(transport=httpx.MockTransport(gateway)),
        tokens=FakeTokens(),
        resolver=dns or resolver(),
        out=out,
        err=err_stream,
    )
    return code, json.loads(out.getvalue())


def result(report: dict, check_id: str) -> dict[str, Any]:
    return next(item for item in report["results"] if item["id"] == check_id)


# ------------------------------------------------------------------------------------------------ the whole run
def test_a_healthy_environment_passes_every_check_in_order() -> None:
    code, report = run(FakeGateway())
    assert code == EXIT_PASSED
    assert report["passed"] is True
    assert [item["id"] for item in report["results"]] == ["DNS", "T3", "T14", "T1", "T11", "T4", "T6", "T8", "T5"]
    assert result(report, "T14")["evidence"] == {"status": 401, "error_code": "subscription_key_missing"}
    assert report["environment"] == "dev"
    assert report["marker"].startswith("SMOKE-")
    assert result(report, "T5")["evidence"]["retry_after"] == "41"


def test_the_app_check_runs_before_t5_when_app_url_is_set(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(checks, "APP_READY_INTERVAL_SECONDS", 0)
    code, report = run(FakeGateway(), {**ENV, "APP_URL": f"https://{APP_HOST}"})
    assert code == EXIT_PASSED
    ids = [item["id"] for item in report["results"]]
    assert ids.index("APP") < ids.index("T5")
    assert result(report, "APP")["evidence"]["policy_question"]["citations"] == ["LEAVE-01"]


def test_selection_runs_only_the_named_checks() -> None:
    code, report = run(FakeGateway(), {**ENV, "SMOKE_TESTS": "t3, dns"})
    assert code == EXIT_PASSED
    assert [item["id"] for item in report["results"]] == ["DNS", "T3"]


def test_report_never_contains_a_token_or_the_key() -> None:
    out, err_stream = io.StringIO(), io.StringIO()
    main(
        ENV,
        http=httpx.Client(transport=httpx.MockTransport(FakeGateway())),
        tokens=FakeTokens(),
        resolver=resolver(),
        out=out,
        err=err_stream,
    )
    for text in (out.getvalue(), err_stream.getvalue()):
        for secret in (APP_TOKEN, PROBE_TOKEN, VAULT_TOKEN, GATEWAY_KEY):
            assert secret not in text


# ------------------------------------------------------------------------------------------------ the gateway key
def test_the_key_is_read_once_with_the_app_identity() -> None:
    gateway, tokens = FakeGateway(), FakeTokens()
    main(
        ENV,
        http=httpx.Client(transport=httpx.MockTransport(gateway)),
        tokens=tokens,
        resolver=resolver(),
        out=io.StringIO(),
        err=io.StringIO(),
    )
    assert gateway.vault_reads == 1
    assert (APP_CLIENT_ID, checks.KEY_VAULT_SCOPE) in tokens.requests
    assert (PROBE_CLIENT_ID, checks.KEY_VAULT_SCOPE) not in tokens.requests  # the probe never reads the key


def test_an_unreadable_key_fails_the_checks_that_need_it_and_says_why() -> None:
    gateway = FakeGateway()
    gateway.vault_status = 403
    code, report = run(gateway)
    assert code == EXIT_FAILED
    failed = {item["id"] for item in report["results"] if not item["passed"]}
    assert failed == {"T3", "T1", "T11", "T4", "T6", "T5"}
    assert "GatewayKeyError" in result(report, "T1")["detail"]
    assert "could not be read from https://kvagentstadevabcde.vault.azure.net" in result(report, "T1")["detail"]
    assert result(report, "T14")["passed"] is True  # needs no key


# ---------------------------------------------------------------------------------------------- each failure is caught
@pytest.mark.parametrize(
    ("check_id", "response"),
    [
        ("T3", httpx.Response(200, json={"choices": [{}], "usage": {"total_tokens": 1}})),  # a key alone gets in
        ("T14", httpx.Response(200, json={"choices": [{}], "usage": {"total_tokens": 1}})),  # a token alone gets in
        ("T4", httpx.Response(200, json={"choices": [{}], "usage": {"total_tokens": 1}})),  # probe identity accepted
        (
            "T6",
            httpx.Response(200, json={"choices": [{}], "usage": {"total_tokens": 1}}),
        ),  # injection reached the model
        ("T6", err(403, "caller_not_onboarded")),  # a 403 for the wrong reason is not a content-safety block
        ("T5", err(500, "backend_error")),
    ],
)
def test_a_misbehaving_gateway_fails_the_run(check_id: str, response: httpx.Response) -> None:
    gateway = FakeGateway()
    gateway.overrides[check_id] = lambda _: response
    code, report = run(gateway)
    assert code == EXIT_FAILED
    assert result(report, check_id)["passed"] is False
    assert all(item["passed"] for item in report["results"] if item["id"] != check_id)


def test_t5_fails_without_retry_after() -> None:
    gateway = FakeGateway(tokens_per_minute_requests=0)
    gateway.overrides["T5"] = lambda _: err(429, "token_limit")
    code, report = run(gateway)
    assert code == EXIT_FAILED
    assert "Retry-After" in result(report, "T5")["detail"]


def test_t5_fails_when_the_limit_never_triggers() -> None:
    code, report = run(FakeGateway(tokens_per_minute_requests=1000))
    assert code == EXIT_FAILED
    assert result(report, "T5")["evidence"]["statuses"] == [200] * 10


def test_t1_fails_without_usage() -> None:
    gateway = FakeGateway()
    original = gateway.__call__

    def no_usage(request: httpx.Request) -> httpx.Response:
        response = original(request)
        if request.url.path.endswith("/chat/completions") and response.status_code == 200:
            return httpx.Response(200, json={"choices": [{"message": {"content": "hi"}}]})
        return response

    code, report = run(no_usage)  # type: ignore[arg-type]
    assert code == EXIT_FAILED
    assert result(report, "T1")["passed"] is False


def test_t1_names_its_chat_operation_for_t13() -> None:
    gateway = FakeGateway()
    _, report = run(gateway)
    t1 = result(report, "T1")
    assert t1["passed"] is True
    operation_id = t1["evidence"]["chat"]["operation_id"]
    assert len(operation_id) == 32
    # The chat call's traceparent carries the operation ID the usage ledger records (ADR-051).
    assert gateway.t1_traceparents == [gateway.t1_traceparents[0]]
    assert gateway.t1_traceparents[0].startswith(f"00-{operation_id}-")
    assert f"--operation-id {operation_id} --total-tokens 20" in t1["detail"]


@pytest.mark.parametrize(
    ("addresses", "passed"),
    [
        (["10.60.0.70"], True),
        (["10.60.0.70", "10.60.0.71"], True),
        (["20.10.10.10"], False),  # public answer: the privatelink zone is not linked to the app VNet
        (["10.60.4.10"], False),  # private but not in the hub's snet-pe
        ([], False),
    ],
)
def test_dns_check(addresses: list[str], passed: bool) -> None:
    dns = resolver(**{GW_HOST.replace(".", "_"): addresses})
    _, report = run(FakeGateway(), dns=dns)
    assert result(report, "DNS")["passed"] is passed


@pytest.mark.parametrize(
    ("addresses", "direct", "passed"),
    [
        (["20.1.2.3"], httpx.Response(403), True),  # public answer, public access disabled
        (["20.1.2.3"], httpx.ConnectTimeout("nsg"), True),  # nsg-aca denies the internet
        ([], httpx.ConnectError("nxdomain"), True),
        (["10.60.0.80"], httpx.Response(403), False),  # a private record would be a bypass path
        (["20.1.2.3"], httpx.Response(401), False),  # reachable: only auth stopped it
        (["20.1.2.3"], httpx.Response(200), False),
    ],
)
def test_t8(addresses: list[str], direct: httpx.Response | Exception, passed: bool) -> None:
    gateway = FakeGateway()
    gateway.foundry = direct
    dns = resolver(**{FOUNDRY_HOST.replace(".", "_"): addresses})
    _, report = run(gateway, dns=dns)
    assert result(report, "T8")["passed"] is passed


def test_a_check_that_raises_is_reported_and_the_others_still_run() -> None:
    gateway = FakeGateway()

    def boom(_: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("gateway unreachable")

    gateway.overrides["T4"] = boom
    code, report = run(gateway)
    assert code == EXIT_FAILED
    assert "ConnectError" in result(report, "T4")["detail"]
    assert len(report["results"]) == 9


# ------------------------------------------------------------------------------------------------ T11
def test_t11_passes_when_the_values_come_back_and_names_its_operation() -> None:
    gateway = FakeGateway()
    code, report = run(gateway)
    assert code == EXIT_PASSED
    t11 = result(report, "T11")
    assert t11["passed"] is True
    assert t11["evidence"]["restored"] == {"name": True, "record number": True, "phone": True}
    operation_id = t11["evidence"]["operation_id"]
    assert len(operation_id) == 32
    assert all(c in "0123456789abcdef" for c in operation_id)
    # The traceparent carries the operation ID, so the gateway's traces of this call can be found by it.
    assert gateway.traceparents[0].startswith(f"00-{operation_id}-")
    assert gateway.traceparents[0].endswith("-01")
    assert f"--operation-id {operation_id}" in t11["detail"]


@pytest.mark.parametrize(
    ("answer", "missing"),
    [
        ("[[PERSON_1]], MRN [[MRN_1]], phone [[PHONE_1]]", "name, record number, phone"),  # restore did not run
        ("Jordan Avery, MRN 4471923, phone [[ PHONE_1 ]]", "phone"),  # one placeholder left
        ("Jordan Avery, MRN 4471923", "phone"),  # a value dropped
    ],
)
def test_t11_fails_when_a_value_is_not_restored(answer: str, missing: str) -> None:
    gateway = FakeGateway()
    gateway.overrides["T11"] = lambda _: httpx.Response(200, json={"choices": [{"message": {"content": answer}}]})
    code, report = run(gateway)
    assert code == EXIT_FAILED
    t11 = result(report, "T11")
    assert t11["passed"] is False
    assert f"not restored: {missing}" in t11["detail"] or t11["evidence"]["placeholders_left"] is True


@pytest.mark.parametrize("code_", ["pii_check_unavailable", "streaming_not_supported"])
def test_t11_fails_on_a_refusal(code_: str) -> None:
    gateway = FakeGateway()
    gateway.overrides["T11"] = lambda _: err(503, code_)
    _, report = run(gateway)
    t11 = result(report, "T11")
    assert t11["passed"] is False
    assert t11["evidence"]["error_code"] == code_
    assert t11["detail"] == f"expected 200, got 503 {code_}"


def test_t11_report_never_contains_the_answer() -> None:
    _, report = run(FakeGateway())
    assert "Jordan Avery" not in json.dumps(result(report, "T11")["evidence"])


def test_answer_text_handles_malformed_bodies() -> None:
    assert checks.answer_text(httpx.Response(200, json={"choices": []})) == ""
    assert checks.answer_text(httpx.Response(200, text="<html>")) == ""
    assert checks.answer_text(httpx.Response(200, json={"choices": [{"message": {"content": None}}]})) == ""
    assert checks.answer_text(httpx.Response(200, json={"choices": [{"message": {"content": "hi"}}]})) == "hi"


# ------------------------------------------------------------------------------------------------ configuration
def test_missing_configuration_exits_2_without_calling_anything() -> None:
    gateway = FakeGateway()
    calls: list[httpx.Request] = []

    def recording(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return gateway(request)

    out = io.StringIO()
    code = main(
        {"GATEWAY_URL": f"https://{GW_HOST}"},
        http=httpx.Client(transport=httpx.MockTransport(recording)),
        tokens=FakeTokens(),
        resolver=resolver(),
        out=out,
        err=io.StringIO(),
    )
    assert code == EXIT_CONFIG
    assert "missing environment variables" in json.loads(out.getvalue())["error"]
    assert calls == []


@pytest.mark.parametrize(
    ("name", "value", "message"),
    [
        ("PROBE_CLIENT_ID", APP_CLIENT_ID, "different identity"),
        ("AZURE_CLIENT_ID", "not-a-guid", "GUID"),
        ("GATEWAY_SUBNET_CIDR", "10.60.0.65/26", "IPv4 network"),
        ("GATEWAY_URL", "http://insecure", "https"),
        ("FOUNDRY_HOST", "https://x", "host name"),
        ("T5_MAX_REQUESTS", "0", "between"),
        ("APP_URL", "ftp://x", "http"),
        ("GATEWAY_KEY_SECRET_URI", "https://example.com/secrets/x", "vault.azure.net"),
        ("GATEWAY_KEY_SECRET_URI", f"{KEY_SECRET_URI}/0123abcd", "without a version"),
    ],
)
def test_invalid_configuration(name: str, value: str, message: str) -> None:
    with pytest.raises(ConfigError, match=message):
        load_config({**ENV, name: value})


def test_urls_are_built_for_the_classic_api() -> None:
    config = load_config({**ENV, "GATEWAY_URL": f"https://{GW_HOST}/openai/"})
    assert config.chat_url == (
        f"https://{GW_HOST}/openai/deployments/gpt-5-mini/chat/completions?api-version=2024-10-21"
    )
    assert config.embeddings_url.endswith("/deployments/text-embedding-3-small/embeddings?api-version=2024-10-21")
    assert config.token_scope == "api://app-aigw-dev/.default"


# ------------------------------------------------------------------------------------------------ pure helpers
@pytest.mark.parametrize(("value", "valid"), [("41", True), ("0", True), (None, False), ("", False), ("soon", False)])
def test_retry_after(value: str | None, valid: bool) -> None:
    assert checks.valid_retry_after(value) is valid


def test_error_code_handles_non_json() -> None:
    assert checks.error_code(httpx.Response(403, text="<html>")) is None
    assert checks.error_code(err(403, "content_blocked")) == "content_blocked"
