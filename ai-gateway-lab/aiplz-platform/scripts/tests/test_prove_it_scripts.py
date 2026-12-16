"""T2, T7, T9, T10, T11 and T12 (guide page 13): the pure parts, with fake HTTP and az."""

from __future__ import annotations

import json

from conftest import FakeRunner

import t2_public_refused as t2
import t7_showback as t7
import t9_gateway_public_access as t9
import t10_policy_denies as t10
import t11_pii_logs as t11
import t12_foundry_agent as t12
from pipeline_lib import LabNames, Result, foundry_agents_enabled

RG_ID = "/subscriptions/x/resourceGroups/rg-aiplz-gw-dev-eus2"


# ---------------------------------------------------------------------------------------------- T2
def test_t2_403_passes() -> None:
    verdict = t2.classify("dev", "h", t2.Probe(True, 403, None), require_up=False)
    assert verdict.result == "PASS"


def test_t2_any_other_status_fails() -> None:
    assert t2.classify("dev", "h", t2.Probe(True, 404, None), require_up=False).result == "FAIL"
    assert t2.classify("dev", "h", t2.Probe(True, 200, None), require_up=False).result == "FAIL"


def test_t2_down_environment_is_skipped_unless_required() -> None:
    probe = t2.Probe(False, None, "Name or service not known")
    assert t2.classify("prod", "h", probe, require_up=False).result == "SKIP"
    assert t2.classify("prod", "h", probe, require_up=True).result == "FAIL"


def switch(tmp_path, **envs: bool):
    """A copy of environments/<env>/gateway.tfvars with foundry_agents_enabled set per environment."""
    for env, on in envs.items():
        (tmp_path / env).mkdir(parents=True, exist_ok=True)
        (tmp_path / env / "gateway.tfvars").write_text(f"# test\nfoundry_agents_enabled = {str(on).lower()} # comment\n")
    return tmp_path


def test_t2_main_probes_both_closed_gateways(capsys, tmp_path) -> None:
    seen = []

    def prober(url: str, timeout: float, data: bytes | None = None) -> t2.Probe:
        seen.append((url, data))
        return t2.Probe(True, 403, None)

    environments = switch(tmp_path, dev=False, prod=False)
    assert t2.main(["--suffix", "abcde", "--environments-dir", str(environments)], prober=prober) == 0
    assert seen == [("https://apim-aiplz-dev-eus2-abcde.azure-api.net/", None), ("https://apim-aiplz-prod-eus2-abcde.azure-api.net/", None)]
    assert json.loads(capsys.readouterr().out)["test"] == "T2"


def foundry_prober(private: t2.Probe, foundry: t2.Probe, seen: list):
    def prober(url: str, timeout: float, data: bytes | None = None, key: str | None = None) -> t2.Probe:
        seen.append((url, key))
        return foundry if "/foundry/openai/" in url else private

    return prober


OPENAI_URL = "https://apim-aiplz-dev-eus2-abcde.azure-api.net/openai/deployments/gpt-5-mini/chat/completions?api-version=2024-10-21"
FOUNDRY_URL = (
    "https://apim-aiplz-dev-eus2-abcde.azure-api.net/foundry/openai/deployments/gpt-5-mini/chat/completions?api-version=2024-10-21"
)
MISSING = t2.Probe(True, 401, None, "subscription_key_missing")


def test_t2_with_the_foundry_entrance_needs_a_key_on_both_entrances(capsys, tmp_path) -> None:
    seen: list = []
    prober = foundry_prober(MISSING, MISSING, seen)
    environments = switch(tmp_path, dev=True, prod=False)
    assert t2.main(["--suffix", "abcde", "--environment", "dev", "--environments-dir", str(environments)], prober=prober) == 0
    assert seen == [(OPENAI_URL, None), (FOUNDRY_URL, None)]
    result = json.loads(capsys.readouterr().out)["results"][0]
    assert result["result"] == "PASS"
    assert "401 subscription_key_missing" in result["detail"]


def test_t2_with_an_apps_key_proves_the_private_source_check(capsys, tmp_path, monkeypatch) -> None:
    seen: list = []
    key = "gateway-key-0123456789abcdef"
    monkeypatch.setenv("AIPLZ_T2_KEY", key)
    prober = foundry_prober(t2.Probe(True, 403, None, "private_access_only"), t2.Probe(True, 401, None, "subscription_key_invalid"), seen)
    environments = switch(tmp_path, dev=True, prod=False)
    argv = ["--suffix", "abcde", "--environment", "dev", "--environments-dir", str(environments), "--key-env", "AIPLZ_T2_KEY"]
    assert t2.main(argv, prober=prober) == 0
    assert seen == [(OPENAI_URL, key), (FOUNDRY_URL, key)]
    out = capsys.readouterr().out
    assert "403 private_access_only" in json.loads(out)["results"][0]["detail"]
    assert key not in out


def test_t2_key_env_must_hold_a_key(capsys, tmp_path, monkeypatch) -> None:
    monkeypatch.delenv("AIPLZ_T2_KEY", raising=False)
    environments = switch(tmp_path, dev=True, prod=False)
    argv = ["--suffix", "abcde", "--environment", "dev", "--environments-dir", str(environments), "--key-env", "AIPLZ_T2_KEY"]
    assert t2.main(argv, prober=foundry_prober(MISSING, MISSING, [])) == 2
    assert "AIPLZ_T2_KEY" in capsys.readouterr().err


def test_t2_with_the_foundry_entrance_fails_when_an_entrance_answers_the_internet() -> None:
    answers = {
        "no key check": (t2.Probe(True, 401, None, "unauthorized"), t2.Probe(True, 401, None, "unauthorized")),
        "closed by mistake": (t2.Probe(True, 403, None, None), t2.Probe(True, 403, None, None)),
        "foundry open": (MISSING, t2.Probe(True, 200, None, None)),
        "openai open": (t2.Probe(True, 200, None, None), MISSING),
    }
    for case, (private, foundry) in answers.items():
        verdict = t2.classify_foundry("dev", "h", private, foundry, require_up=False)
        assert verdict.result == "FAIL", case
    keyed = {
        "token check only": (t2.Probe(True, 401, None, "unauthorized"), t2.Probe(True, 401, None, "subscription_key_invalid")),
        "key opens foundry": (t2.Probe(True, 403, None, "private_access_only"), t2.Probe(True, 401, None, "unauthorized")),
    }
    for case, (private, foundry) in keyed.items():
        verdict = t2.classify_foundry("dev", "h", private, foundry, require_up=False, keyed=True)
        assert verdict.result == "FAIL", case
    assert "see T9" in t2.classify_foundry("dev", "h", *answers["closed by mistake"], require_up=False).detail
    down = t2.Probe(False, None, "Name or service not known")
    assert t2.classify_foundry("dev", "h", down, down, require_up=False).result == "SKIP"
    assert t2.classify_foundry("dev", "h", down, down, require_up=True).result == "FAIL"


def test_t2_reads_the_error_code_of_the_uniform_body() -> None:
    assert t2._error_code(b'{"error": {"code": "private_access_only", "message": "x"}}') == "private_access_only"
    assert t2._error_code(b"<html>403</html>") is None


def test_the_foundry_entrance_is_on_in_both_environments() -> None:
    assert foundry_agents_enabled("dev")
    assert foundry_agents_enabled("prod")


# ---------------------------------------------------------------------------------------------- T7
ANSWER = {
    "tables": [
        {
            "columns": [{"name": "app"}, {"name": "model"}, {"name": "env"}, {"name": "tokens"}],
            "rows": [["staff-assistant", "gpt-5-mini", "dev", 812], ["staff-assistant", "text-embedding-3-small", "dev", 40]],
        }
    ]
}


def test_t7_rows_and_verdict() -> None:
    rows = t7.rows_from_answer(ANSWER)
    assert rows[0] == {"app": "staff-assistant", "model": "gpt-5-mini", "env": "dev", "tokens": 812}
    assert t7.passing(rows, "staff-assistant", "dev")
    assert not t7.passing(rows, "staff-assistant", "prod")
    assert not t7.passing([{"app": "staff-assistant", "env": "dev", "tokens": 0}], "staff-assistant", "dev")


def test_t7_waits_for_metrics(capsys) -> None:
    answers = [{"tables": []}, ANSWER]
    runner = FakeRunner(lambda args, env: answers.pop(0))
    assert t7.main(["--environment", "dev", "--poll-seconds", "1", "--wait-minutes", "1"], runner=runner, sleep=lambda s: None) == 0
    query = runner.calls[0][0]
    assert query[query.index("--app") + 1] == "appi-aiplz-dev-eus2"
    assert query[query.index("--resource-group") + 1] == "rg-aiplz-mon-dev-eus2"
    assert "'Total Tokens'" in query[query.index("--analytics-query") + 1]


# ---------------------------------------------------------------------------------------------- T9
def apim(answer: Result) -> FakeRunner:
    return FakeRunner(lambda args, env: answer)


def test_t9_disabled_passes() -> None:
    names = LabNames(environment="dev", suffix="abcde")
    answer = Result(0, json.dumps({"publicNetworkAccess": "Disabled", "sku": "StandardV2", "state": "Succeeded"}), "")
    assert t9.check(apim(answer), names, require_up=False).result == "PASS"


def test_t9_enabled_fails() -> None:
    names = LabNames(environment="dev", suffix="abcde")
    answer = Result(0, json.dumps({"publicNetworkAccess": "Enabled"}), "")
    assert t9.check(apim(answer), names, require_up=False).result == "FAIL"


def test_t9_with_the_foundry_entrance_expects_public_access_on() -> None:
    names = LabNames(environment="dev", suffix="abcde")
    enabled = Result(0, json.dumps({"publicNetworkAccess": "Enabled"}), "")
    disabled = Result(0, json.dumps({"publicNetworkAccess": "Disabled"}), "")
    assert t9.check(apim(enabled), names, require_up=False, foundry=True).result == "PASS"
    verdict = t9.check(apim(disabled), names, require_up=False, foundry=True)
    assert verdict.result == "FAIL"
    assert "Foundry prompt agents cannot reach the gateway" in verdict.detail


def test_t9_main_reads_the_switch_per_environment(capsys, tmp_path) -> None:
    runner = FakeRunner(
        lambda args, env: json.dumps({"publicNetworkAccess": "Enabled" if "apim-aiplz-dev-eus2-abcde" in args else "Disabled"})
    )
    environments = switch(tmp_path, dev=True, prod=False)
    assert t9.main(["--suffix", "abcde", "--environments-dir", str(environments)], runner=runner) == 0
    results = json.loads(capsys.readouterr().out)["results"]
    assert [r["result"] for r in results] == ["PASS", "PASS"]
    assert "Foundry entrance" in results[0]["detail"]


def test_t9_missing_gateway_is_down() -> None:
    names = LabNames(environment="prod", suffix="abcde")
    answer = Result(3, "", "(ResourceNotFound) The Resource 'Microsoft.ApiManagement/service/x' was not found.")
    assert t9.check(apim(answer), names, require_up=False).result == "SKIP"
    assert t9.check(apim(answer), names, require_up=True).result == "FAIL"


# ---------------------------------------------------------------------------------------------- T10
def test_t10_policy_denial_passes() -> None:
    runner = FakeRunner(
        lambda args, env: Result(1, "", "(RequestDisallowedByPolicy) Resource 'aif-policy-test-abcde' was disallowed by policy.")
    )
    report = t10.run(runner, LabNames(environment="dev", suffix="abcde"), "abcde")
    assert report["result"] == "PASS"
    create = runner.calls[0][0]
    body = json.loads(create[create.index("--properties") + 1])
    assert body["properties"]["publicNetworkAccess"] == "Enabled"
    assert create[create.index("--resource-group") + 1] == "rg-aiplz-gw-dev-eus2"


def test_t10_created_account_fails_and_is_cleaned_up() -> None:
    def handler(args, env):
        if args[:3] == ["az", "resource", "create"]:
            return {"id": f"{RG_ID}/providers/Microsoft.CognitiveServices/accounts/aif-policy-test-abcde"}
        return ""

    runner = FakeRunner(handler)
    report = t10.run(runner, LabNames(environment="dev", suffix="abcde"), "abcde")
    assert report["result"] == "FAIL"
    commands = [a[:3] for a, _ in runner.calls]
    assert ["az", "resource", "delete"] in commands
    assert ["az", "cognitiveservices", "account"] in commands  # purged, so the name is free again


def test_t10_model_deployment_in_an_agent_resource_group_is_denied(capsys) -> None:
    runner = FakeRunner(lambda args, env: Result(1, "", "(RequestDisallowedByPolicy) Resource 't10-policy-test' was disallowed by policy."))
    assert t10.main(["--environment", "dev", "--suffix", "abcde"], runner=runner) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["result"] == "PASS"
    assert set(report["checks"]) == {"public_ai_account", "model_deployment_outside_platform"}
    create = runner.calls[1][0]
    assert create[create.index("--resource-group") + 1] == "rg-agent-sta-dev-eus2"
    assert create[create.index("--resource-type") + 1] == "Microsoft.CognitiveServices/accounts/deployments"
    assert create[create.index("--name") + 1] == "aif-agent-sta-dev-eus2-abcde/t10-policy-test"


def test_t10_a_created_deployment_fails_and_is_deleted() -> None:
    def handler(args, env):
        if args[:3] == ["az", "resource", "create"]:
            account = "/subscriptions/x/resourceGroups/rg-agent-sta-dev-eus2/providers/Microsoft.CognitiveServices/accounts/a"
            return {"id": f"{account}/deployments/t10-policy-test"}
        return ""

    runner = FakeRunner(handler)
    report = t10.run_deployment(runner, LabNames(environment="dev", suffix="abcde"))
    assert report["result"] == "FAIL"
    assert "model deployment guardrail is missing" in report["detail"]
    assert runner.calls[-1][0][:3] == ["az", "resource", "delete"]


def test_t10_other_errors_are_inconclusive() -> None:
    runner = FakeRunner(lambda args, env: Result(1, "", "AuthorizationFailed"))
    assert t10.run(runner, LabNames(environment="dev", suffix="abcde"), "abcde")["result"] == "FAIL"
    assert t10.classify(1, "AuthorizationFailed") == "ERROR"


# ---------------------------------------------------------------------------------------------- T11
OPERATION = "4bf92f3577b34da6a3ce929d0e0e4736"


def traces(*rows: tuple[str, str, str]) -> dict:
    """An `az monitor app-insights query` answer with (direction, content, message) rows."""
    columns = [{"name": "timestamp"}, {"name": "direction"}, {"name": "app"}, {"name": "content"}, {"name": "message"}]
    return {"tables": [{"columns": columns, "rows": [["t", d, "staff-assistant", c, m] for d, c, m in rows]}]}


MASKED_PROMPT = (
    "prompt",
    "masked",
    "system: Text in [[double brackets]] ...\nuser: Repeat exactly: [[PERSON_1]], MRN [[MRN_1]], phone [[PHONE_1]]\n",
)
MASKED_COMPLETION = ("completion", "masked", "choice 0 (stop): [[PERSON_1]], MRN [[ MRN_1 ]], phone [[PHONE_1]]\n")


def test_t11_masked_prompt_and_completion_pass() -> None:
    verdict = t11.judge(t11.rows_from_answer(traces(MASKED_PROMPT, MASKED_COMPLETION)))
    assert verdict["passed"] is True
    assert verdict["traces"][0]["placeholders_found"] == ["name", "phone", "record number"]
    assert "Repeat exactly" not in json.dumps(verdict)  # evidence never carries trace text


def test_t11_an_original_value_fails() -> None:
    leaked = ("prompt", "masked", "user: Repeat exactly: [[PERSON_1]], MRN [[MRN_1]], phone 555-0142\n")
    verdict = t11.judge(t11.rows_from_answer(traces(leaked, MASKED_COMPLETION)))
    assert verdict["passed"] is False
    assert verdict["waiting"] is False
    assert "original values in the traces: phone" in verdict["problems"]
    assert "no placeholder for: phone (the detector missed it)" in verdict["problems"]


def test_t11_an_original_in_the_completion_fails() -> None:
    verdict = t11.judge(t11.rows_from_answer(traces(MASKED_PROMPT, ("completion", "masked", "Jordan Avery"))))
    assert verdict["passed"] is False
    assert verdict["problems"] == ["original values in the traces: name"]


def test_t11_sizes_only_fails() -> None:
    verdict = t11.judge(t11.rows_from_answer(traces(("prompt", "metadata-only", "metadata only: 58 characters"), MASKED_COMPLETION)))
    assert verdict["passed"] is False
    assert verdict["waiting"] is False
    assert "log_content is false" in verdict["problems"][0]


def test_t11_waits_for_both_traces(capsys) -> None:
    answers = [{"tables": []}, traces(MASKED_PROMPT), traces(MASKED_PROMPT, MASKED_COMPLETION)]
    runner = FakeRunner(lambda args, env: answers.pop(0))
    code = t11.main(
        ["--environment", "dev", "--operation-id", OPERATION.upper(), "--poll-seconds", "1", "--wait-minutes", "1"],
        runner=runner,
        sleep=lambda s: None,
    )
    assert code == 0
    assert len(runner.calls) == 3
    query = runner.calls[0][0]
    assert query[query.index("--app") + 1] == "appi-aiplz-dev-eus2"
    assert query[query.index("--resource-group") + 1] == "rg-aiplz-mon-dev-eus2"
    assert f"operation_Id == '{OPERATION}'" in query[query.index("--analytics-query") + 1]
    assert json.loads(capsys.readouterr().out.split("waiting 1 s\n")[-1])["result"] == "PASS"


def test_t11_gives_up_without_traces(capsys) -> None:
    runner = FakeRunner(lambda args, env: {"tables": []})
    code = t11.main(
        ["--environment", "prod", "--operation-id", OPERATION, "--poll-seconds", "60", "--wait-minutes", "1"],
        runner=runner,
        sleep=lambda s: None,
    )
    assert code == 1
    assert len(runner.calls) == 2
    assert "no prompt trace for this operation yet" in capsys.readouterr().out


def test_t11_rejects_an_operation_id_that_is_not_a_trace_id(capsys) -> None:
    runner = FakeRunner()
    assert t11.main(["--environment", "dev", "--operation-id", "' or 1==1 //"], runner=runner) == 1
    assert runner.calls == []


# ---------------------------------------------------------------------------------------------- T12
class FakeFoundry:
    """The project endpoint: records calls and answers the agent creation, the response and the clean-up."""

    def __init__(self, text: str, create_status: int = 201, response_status: int = 200) -> None:
        self.text, self.create_status, self.response_status = text, create_status, response_status
        self.calls: list[tuple[str, str, dict | None]] = []

    def __call__(self, method: str, url: str, token: str, body: dict | None, timeout: float) -> tuple[int, dict]:
        self.calls.append((method, url, body))
        if method == "POST" and "/versions" in url:
            return self.create_status, {"name": t12.AGENT, "version": "1"}
        if method == "POST":
            return self.response_status, {"output": [{"type": "message", "content": [{"type": "output_text", "text": self.text}]}]}
        return 204, {}


FOUNDRY_PROMPT = ("prompt", "masked", "system: ...\nuser: Repeat exactly: [[PERSON_1]], MRN [[MRN_1]], phone [[PHONE_1]]\n")
FOUNDRY_COMPLETION = ("completion", "masked", "choice 0 (stop): [[PERSON_1]], MRN [[MRN_1]], phone [[PHONE_1]]\n")


def az_t12(answers: list) -> FakeRunner:
    def handler(args, env):
        if args[:3] == ["az", "account", "get-access-token"]:
            return "token\n"
        return answers.pop(0)

    return FakeRunner(handler)


def test_t12_prompt_agent_through_the_gateway_passes(capsys) -> None:
    foundry = FakeFoundry("Jordan Avery, MRN 4471923, phone 555-0142")
    runner = az_t12([{"tables": []}, traces(FOUNDRY_PROMPT, FOUNDRY_COMPLETION)])
    code = t12.main(
        ["--environment", "dev", "--suffix", "abcde", "--poll-seconds", "1", "--wait-minutes", "1"],
        runner=runner,
        call=foundry,
        sleep=lambda s: None,
    )
    out = capsys.readouterr().out
    assert code == 0, out
    report = json.loads(out.split("waiting 1 s\n")[-1])
    assert report["result"] == "PASS"
    assert report["model"] == "aiplz-gateway/gpt-5-mini"
    assert report["project"] == "proj-agent-sta-fdry-dev"  # the Foundry agent's own project (ADR-052)
    create, ask, delete = foundry.calls
    assert (
        create[1]
        == "https://aif-agent-sta-dev-eus2-abcde.services.ai.azure.com/api/projects/proj-agent-sta-fdry-dev/agents/t12-gateway-check/versions?api-version=2025-11-15-preview"
    )
    assert create[2]["definition"] == {"kind": "prompt", "model": "aiplz-gateway/gpt-5-mini", "instructions": t12.INSTRUCTIONS}
    assert "/openai/responses?" in ask[1]
    assert ask[2]["agent_reference"] == {"name": t12.AGENT, "type": "agent_reference"}
    assert ask[2]["input"] == t12.PROMPT
    assert delete[0] == "DELETE"
    query = runner.calls[1][0][runner.calls[1][0].index("--analytics-query") + 1]
    assert "customDimensions.entrance) == 'foundry'" in query
    assert "== 'staff-assistant-foundry'" in query
    assert "Jordan" not in json.dumps(report["traces"])  # evidence never carries trace text


def test_t12_placeholders_in_the_answer_fail_and_the_agent_is_still_deleted(capsys) -> None:
    foundry = FakeFoundry("[[PERSON_1]], MRN [[MRN_1]], phone [[PHONE_1]]")
    code = t12.main(["--environment", "dev", "--suffix", "abcde"], runner=az_t12([]), call=foundry, sleep=lambda s: None)
    report = json.loads(capsys.readouterr().out)
    assert code == 1
    assert report["result"] == "FAIL"
    assert "placeholders came back: restore failed" in report["agent"]["problem"]
    assert foundry.calls[-1][0] == "DELETE"


def test_t12_a_leak_in_the_gateway_traces_fails(capsys) -> None:
    leaked = ("prompt", "masked", "user: Repeat exactly: Jordan Avery, MRN [[MRN_1]], phone [[PHONE_1]]\n")
    foundry = FakeFoundry("Jordan Avery, MRN 4471923, phone 555-0142")
    code = t12.main(["--environment", "dev", "--suffix", "abcde"], runner=az_t12([traces(leaked, FOUNDRY_COMPLETION)]), call=foundry)
    report = json.loads(capsys.readouterr().out)
    assert code == 1
    assert "original values in the traces: name" in report["traces"]["problems"]


def test_t12_a_refused_agent_call_fails_without_waiting(capsys) -> None:
    foundry = FakeFoundry("", response_status=403)
    code = t12.main(["--environment", "prod", "--suffix", "abcde"], runner=az_t12([]), call=foundry)
    report = json.loads(capsys.readouterr().out)
    assert code == 1
    assert "answered 403" in report["agent"]["problem"]
    assert [c[0] for c in foundry.calls] == ["POST", "POST", "DELETE"]


def test_t12_reads_output_text_either_way() -> None:
    assert t12.answer_text({"output_text": "a"}) == "a"
    assert t12.answer_text({"output": [{"content": [{"text": "b"}, {"type": "x"}]}, None]}) == "b"
