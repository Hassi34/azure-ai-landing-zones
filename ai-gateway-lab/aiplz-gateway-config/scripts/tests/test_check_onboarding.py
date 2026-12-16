"""check_onboarding.py: every rule of brief 5.11 and ADR-048 has a passing and a failing case."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from check_onboarding import allowed_pii_modes, main, read_bool, read_model_deployments, read_string
from conftest import REPO, VALID, write, write_agent
from jsonschema import Draft202012Validator

# The classification table of ADR-048, written out here so the code is tested against the decision, not against itself.
DEFAULT_MODE = {"public": "block", "general": "block", "confidential": "anonymize", "highly_confidential": "off"}
ALSO_ALLOWED = {
    "public": {"anonymize"},
    "general": {"anonymize"},
    "confidential": {"block"},
    "highly_confidential": {"anonymize", "block"},
}
MODES = ("anonymize", "block", "detect", "off")
PAIRS = [(c, m, e) for c in DEFAULT_MODE for m in MODES for e in ("dev", "prod")]


def decision_allows(classification: str, mode: str, env: str) -> bool:
    """detect (forward the original, log masked): dev for any classification, prod for highly_confidential only."""
    if mode == "detect":
        return env == "dev" or classification == "highly_confidential"
    return mode == DEFAULT_MODE[classification] or mode in ALSO_ALLOWED[classification]


def protected(classification: str, mode: str | None = None, env: str = "dev", models: str | None = None) -> str:
    """VALID with another classification, an optional pii_mode (unquoted, as an app would write it), env and models."""
    text = VALID.replace("data_classification: confidential", f"data_classification: {classification}")
    text = text.replace("env: dev", f"env: {env}")
    if models:
        text = text.replace("models: [gpt-5-mini, text-embedding-3-small]", f"models: [{models}]")
    return text + (f"  pii_mode: {mode}\n" if mode else "")


def run(repo: Path, capsys: pytest.CaptureFixture[str]) -> tuple[int, str]:
    code = main([str(repo / "onboarding")])
    captured = capsys.readouterr()
    return code, captured.out + captured.err


def test_the_repository_itself_passes(capsys):
    assert main([str(REPO / "onboarding")]) == 0, capsys.readouterr().err


def test_valid_file_passes(repo, capsys):
    write(repo, "dev/staff-assistant.yaml")
    code, out = run(repo, capsys)
    assert code == 0, out
    assert (
        "OK: 3 onboarding file(s) and 3 landing-zone file(s)" in out
    )  # the file, the two examples; dev, prod, example


@pytest.mark.parametrize(
    ("relative", "text", "expected"),
    [
        ("dev/staff-assistant.yaml", VALID.replace("env: dev", "env: prod"), "env must equal the folder"),
        ("dev/other-app.yaml", VALID, "app must equal the file name"),
        ("dev/staff-assistant.yaml", VALID.replace("gpt-5-mini, text", "gpt-4o, text"), "not deployments of dev"),
        ("dev/staff-assistant.yaml", VALID.replace("data_origin: synthetic", "data_origin: real"), "data_origin"),
        (
            "dev/staff-assistant.yaml",
            VALID.replace("data_origin: synthetic", "data_classification: synthetic"),
            "'data_origin' is a required property",
        ),
        ("dev/staff-assistant.yaml", VALID.replace("11111111-1111", "AAAAAAAA-1111"), "callers/0/object_id"),
        (
            "dev/staff-assistant.yaml",
            VALID.replace("tokens_per_month: 500000", "tokens_per_month: 4000"),
            "must be at least tokens_per_minute",
        ),
        (
            "dev/staff-assistant.yaml",
            VALID.replace("tokens_per_minute: 5000", 'tokens_per_minute: "5000"'),
            "is not of type 'integer'",
        ),
        (
            "dev/staff-assistant.yaml",
            VALID.replace("prompt_shields: true", "prompt_shields: yes"),
            "is not of type 'boolean'",
        ),
        ("dev/staff-assistant.yaml", VALID + "token_limit: 1000\n", "Additional properties are not allowed"),
        ("dev/staff-assistant.yaml", VALID + "app: other\n", "duplicate key(s) app"),
        (
            "dev/staff-assistant.yaml",
            VALID.replace("11111111-1111-4111-8111-111111111111", "00000000-0000-0000-0000-000000000000"),
            "placeholder object ID",
        ),
        ("dev/staff-assistant.yml", VALID, "only <app>.yaml files and the landing-zones/ folder belong here"),
        ("test/staff-assistant.yaml", VALID, "unexpected entry"),
        ("dev/staff-assistant.yaml", "- just\n- a list\n", "must be a YAML mapping"),
        ("dev/staff-assistant.yaml", "app: [unclosed\n", "not valid YAML"),
        # data_protection (ADR-048)
        ("dev/staff-assistant.yaml", VALID + "  pii_mode: mask\n", "data_protection/pii_mode: 'mask' is not one of"),
        (
            "dev/staff-assistant.yaml",
            VALID + "  extra_categories: [Age, Person]\n",
            "is not one of ['Age', 'Date', 'Hospital', 'Organization', 'Profession']",
        ),
        ("dev/staff-assistant.yaml", VALID + "  extra_categories: [Date, Date]\n", "has non-unique elements"),
        ("dev/staff-assistant.yaml", VALID + "  log_content: yes\n", "is not of type 'boolean'"),
        ("dev/staff-assistant.yaml", VALID + "  redact: true\n", "Additional properties are not allowed"),
        (
            "dev/staff-assistant.yaml",
            VALID.replace("data_protection:\n  data_classification: confidential\n", "data_protection: anonymize\n"),
            "is not of type 'object'",
        ),
        (
            "dev/staff-assistant.yaml",
            VALID.replace("data_protection:\n  data_classification: confidential\n", ""),
            "(file): 'data_protection' is a required property",
        ),
        (
            "dev/staff-assistant.yaml",
            VALID.replace("  data_classification: confidential\n", "  pii_mode: anonymize\n"),
            "data_protection: 'data_classification' is a required property",
        ),
        (
            "dev/staff-assistant.yaml",
            protected("secret"),
            "'secret' is not one of ['public', 'general', 'confidential', 'highly_confidential']",
        ),
    ],
)
def test_each_rule_rejects_a_bad_file(repo, capsys, relative, text, expected):
    write(repo, relative, text)
    code, out = run(repo, capsys)
    assert code == 1
    assert expected in out


@pytest.mark.parametrize(
    "keys",
    ["  pii_mode: block\n  extra_categories: [Age, Date]\n  log_content: false\n", "  log_content: false\n", ""],
)
def test_every_data_protection_key_but_the_classification_is_optional(repo, capsys, keys):
    write(repo, "dev/staff-assistant.yaml", VALID + keys)
    code, out = run(repo, capsys)
    assert code == 0, out


@pytest.mark.parametrize("classification", DEFAULT_MODE)
def test_each_classification_without_a_mode_passes_and_the_schema_names_its_default(repo, capsys, classification):
    write_agent(repo, "dev/staff-assistant.yaml", protected(classification))
    code, out = run(repo, capsys)
    assert code == 0, out
    schema = json.loads((REPO / "onboarding" / "schema.json").read_text(encoding="utf-8"))
    defaults = {}
    for rule in schema["properties"]["data_protection"]["allOf"]:
        if "data_classification" not in rule["if"]["properties"]:
            continue  # the detector rule
        condition = rule["if"]["properties"]["data_classification"]
        for name in condition.get("enum", [condition.get("const")]):
            defaults[name] = rule["then"]["properties"]["pii_mode"]["default"]
    assert defaults[classification] == DEFAULT_MODE[classification]
    assert allowed_pii_modes(classification, "dev")[0] == DEFAULT_MODE[classification]


@pytest.mark.parametrize(("classification", "mode", "env"), [p for p in PAIRS if decision_allows(*p)])
def test_every_mode_a_classification_allows_passes(repo, capsys, classification, mode, env):
    write_agent(
        repo, f"{env}/staff-assistant.yaml", protected(classification, mode, env, models="text-embedding-3-small")
    )
    code, out = run(repo, capsys)
    assert code == 0, out


@pytest.mark.parametrize(("classification", "mode", "env"), [p for p in PAIRS if not decision_allows(*p)])
def test_every_mode_a_classification_refuses_is_reported_in_words(repo, capsys, classification, mode, env):
    write_agent(repo, f"{env}/staff-assistant.yaml", protected(classification, mode, env))
    code, out = run(repo, capsys)
    assert code == 1
    assert f"data_protection/pii_mode: {mode} is not allowed for {classification} data in {env}: " in out
    assert f"(default {DEFAULT_MODE[classification]}; ADR-048)" in out
    assert ("detect forwards the original text" in out) == (mode == "detect")
    # The schema's bare if/then error for the same rule is not repeated.
    assert "is not one of" not in out
    assert "should not be valid" not in out
    assert "FAILED: 1 problem(s)" in out


@pytest.mark.parametrize(("classification", "mode", "env"), PAIRS)
def test_the_schema_the_script_and_the_decision_agree_on_every_pair(classification, mode, env):
    doc = {"env": env, "data_protection": {"data_classification": classification, "pii_mode": mode}}
    schema = json.loads((REPO / "onboarding" / "schema.json").read_text(encoding="utf-8"))
    schema_allows = not [
        e
        for e in Draft202012Validator(schema).iter_errors(doc)
        if list(e.absolute_path) == ["data_protection", "pii_mode"]
    ]
    assert (
        schema_allows == (mode in allowed_pii_modes(classification, env)) == decision_allows(classification, mode, env)
    )


def test_a_highly_confidential_app_on_a_global_deployment_gets_a_warning_not_an_error(repo, capsys):
    write_agent(repo, "dev/staff-assistant.yaml", protected("highly_confidential"))
    code, out = run(repo, capsys)
    assert code == 0, out
    assert "WARNING: models ['gpt-5-mini'] are Global deployments" in out
    assert "lab compromise 'PHI apps on Global deployments'" in out
    assert "OK: 3 onboarding file(s) and 3 landing-zone file(s) checked, 1 warning(s)." in out


@pytest.mark.parametrize(
    "text",
    [protected("highly_confidential", models="text-embedding-3-small"), protected("confidential"), VALID],
)
def test_no_warning_without_phi_on_a_global_deployment(repo, capsys, text):
    write_agent(repo, "dev/staff-assistant.yaml", text)
    code, out = run(repo, capsys)
    assert code == 0, out
    assert "WARNING" not in out


def test_onboarding_tfvars_must_name_the_global_deployments(repo, capsys):
    path = repo / "environments" / "dev" / "onboarding.tfvars"
    text = path.read_text()
    path.write_text(text.replace('global_model_deployments = [\n  "gpt-5-mini",\n]', ""), encoding="utf-8")
    code, out = run(repo, capsys)
    assert code == 1
    assert "no global_model_deployments list" in out
    path.write_text(
        text.replace('global_model_deployments = [\n  "gpt-5-mini"', 'global_model_deployments = [\n  "gpt-4o"')
    )
    code, out = run(repo, capsys)
    assert code == 1
    assert "global_model_deployments ['gpt-4o'] must be deployments of apis.tfvars" in out


def test_an_object_id_may_be_in_one_file_per_environment(repo, capsys):
    write(repo, "dev/staff-assistant.yaml")
    write(repo, "dev/ward-rota.yaml", VALID.replace("app: staff-assistant", "app: ward-rota"))
    code, out = run(repo, capsys)
    assert code == 1
    assert "appears in more than one file: staff-assistant, ward-rota" in out


def test_the_same_object_id_in_dev_and_prod_is_fine(repo, capsys):
    write(repo, "dev/staff-assistant.yaml")
    write(repo, "prod/staff-assistant.yaml", VALID.replace("env: dev", "env: prod"))
    code, out = run(repo, capsys)
    assert code == 0, out


def test_examples_may_keep_placeholders_but_must_match_the_schema(repo, capsys):
    code, out = run(repo, capsys)
    assert code == 0, out
    write(repo, "examples/staff-assistant.yaml", VALID.replace("models: [gpt-5-mini", "models: [gpt-4o"))
    code, out = run(repo, capsys)
    assert code == 1
    assert "not deployments of dev" in out


def test_onboarding_tfvars_must_list_the_same_deployments(repo, capsys):
    path = repo / "environments" / "prod" / "onboarding.tfvars"
    path.write_text(path.read_text().replace('  "text-embedding-3-small",\n', ""), encoding="utf-8")
    code, out = run(repo, capsys)
    assert code == 1
    assert "differs from apis.tfvars" in out


def test_tfvars_list_reader(tmp_path):
    path = tmp_path / "apis.tfvars"
    path.write_text('# comment\nmodel_deployments = [\n  "gpt-5-mini",\n  "text-embedding-3-small",\n]\nother = 1\n')
    assert read_model_deployments(path) == ["gpt-5-mini", "text-embedding-3-small"]
    assert read_model_deployments(tmp_path / "missing.tfvars") is None
    assert read_model_deployments(REPO / "environments" / "dev" / "apis.tfvars") == [
        "gpt-5-mini",
        "text-embedding-3-small",
    ]
    path.write_text('global_model_deployments = [\n  "gpt-5-mini",\n]\n')
    assert read_model_deployments(path) is None  # a longer name is not model_deployments
    assert read_model_deployments(path, "global_model_deployments") == ["gpt-5-mini"]
    for env in ("dev", "prod"):
        assert read_model_deployments(
            REPO / "environments" / env / "onboarding.tfvars", "global_model_deployments"
        ) == ["gpt-5-mini"]


def test_problems_become_azure_pipelines_issues(repo, capsys, monkeypatch):
    monkeypatch.setenv("TF_BUILD", "True")
    write(repo, "dev/staff-assistant.yaml", VALID.replace("env: dev", "env: prod"))
    code, out = run(repo, capsys)
    assert code == 1
    assert (
        "##vso[task.logissue type=error;sourcepath=onboarding/dev/staff-assistant.yaml]env must equal the folder" in out
    )


def test_warnings_become_azure_pipelines_warnings(repo, capsys, monkeypatch):
    monkeypatch.setenv("TF_BUILD", "True")
    write_agent(repo, "dev/staff-assistant.yaml", protected("highly_confidential"))
    code, out = run(repo, capsys)
    assert code == 0, out
    assert (
        "##vso[task.logissue type=warning;sourcepath=onboarding/dev/staff-assistant.yaml]models ['gpt-5-mini'] are "
        "Global deployments" in out
    )


# --------------------------------------------------------------------------------------------- detector (ADR-048)
def switch_deid(repo: Path, env: str = "dev", on: bool = True) -> None:
    """Set deid_enabled in both tfvars files of env, as the platform switch would."""
    for name in ("apis.tfvars", "onboarding.tfvars"):
        path = repo / "environments" / env / name
        text = path.read_text()
        path.write_text(text.replace(f"deid_enabled = {str(not on).lower()}", f"deid_enabled = {str(on).lower()}"))


def test_the_deid_detector_needs_the_service_in_the_environment(repo, capsys):
    text = protected("highly_confidential", "anonymize", models="text-embedding-3-small") + "  detector: deid\n"
    write_agent(repo, "dev/staff-assistant.yaml", text)
    code, out = run(repo, capsys)
    assert code == 1
    assert "data_protection/detector: deid needs the de-identification service, which is off in dev" in out
    switch_deid(repo)
    code, out = run(repo, capsys)
    assert code == 0, out
    assert "WARNING" not in out


@pytest.mark.parametrize("category", ["Hospital", "Organization", "Profession"])
def test_deid_categories_need_the_deid_detector_in_words(repo, capsys, category):
    write(repo, "dev/staff-assistant.yaml", VALID + f"  extra_categories: [{category}]\n")
    code, out = run(repo, capsys)
    assert code == 1
    assert f"data_protection/extra_categories: {category} are found by the de-identification service only" in out
    assert "'detector' is a required property" not in out  # the schema's bare if/then error is not repeated
    assert "FAILED: 1 problem(s)" in out


def test_an_unknown_detector_is_refused(repo, capsys):
    write(repo, "dev/staff-assistant.yaml", VALID + "  detector: presidio\n")
    code, out = run(repo, capsys)
    assert code == 1
    assert "data_protection/detector: 'presidio' is not one of ['language', 'deid']" in out


@pytest.mark.parametrize(
    ("extra", "detector", "allowed"),
    [
        ("[Hospital]", None, False),
        ("[Hospital]", "language", False),
        ("[Hospital, Age]", "deid", True),
        ("[Age, Date]", None, True),
        ("[Age, Date]", "deid", True),
        ("[Profession]", "deid", True),
    ],
)
def test_the_schema_and_the_script_agree_on_deid_categories(repo, capsys, extra, detector, allowed):
    switch_deid(repo)
    text = VALID + f"  extra_categories: {extra}\n" + (f"  detector: {detector}\n" if detector else "")
    doc = {
        "env": "dev",
        "landing_zone": "sta",
        "data_protection": {"data_classification": "confidential", "extra_categories": extra.strip("[]").split(", ")},
    }
    if detector:
        doc["data_protection"]["detector"] = detector
    schema = json.loads((REPO / "onboarding" / "schema.json").read_text(encoding="utf-8"))
    schema_allows = not [e for e in Draft202012Validator(schema).iter_errors(doc) if "allOf" in e.absolute_schema_path]
    write(repo, "dev/staff-assistant.yaml", text)
    code, out = run(repo, capsys)
    assert schema_allows == (code == 0) == allowed, out


def test_phi_masked_with_language_gets_a_warning_where_deid_is_available(repo, capsys):
    switch_deid(repo)
    write_agent(
        repo, "dev/staff-assistant.yaml", protected("highly_confidential", "anonymize", models="text-embedding-3-small")
    )
    code, out = run(repo, capsys)
    assert code == 0, out
    assert (
        "WARNING: highly_confidential data is checked with the language detector although dev has the de-identification service"
        in out
    )


@pytest.mark.parametrize(
    "text",
    [
        protected("highly_confidential", "anonymize", models="text-embedding-3-small"),  # the service is off
        protected("highly_confidential", models="text-embedding-3-small"),  # off: nothing is detected
        protected("confidential"),
    ],
)
def test_no_detector_warning_otherwise(repo, capsys, text):
    write_agent(repo, "dev/staff-assistant.yaml", text)
    code, out = run(repo, capsys)
    assert code == 0, out
    assert "language detector" not in out


def test_onboarding_tfvars_must_say_whether_deid_is_on_like_apis_tfvars(repo, capsys):
    path = repo / "environments" / "prod" / "onboarding.tfvars"
    text = path.read_text()
    path.write_text(text.replace("deid_enabled = false", "deid_enabled = true"))
    code, out = run(repo, capsys)
    assert code == 1
    assert "deid_enabled = true differs from apis.tfvars (False)" in out
    path.write_text(text.replace("deid_enabled = false", ""))
    code, out = run(repo, capsys)
    assert code == 1
    assert "no deid_enabled setting" in out


def test_onboarding_tfvars_must_say_whether_the_usage_pipeline_is_on_like_apis_tfvars(repo, capsys):
    path = repo / "environments" / "dev" / "onboarding.tfvars"
    text = path.read_text()
    path.write_text(text.replace("usage_pipeline_enabled = false", "usage_pipeline_enabled = true"))
    code, out = run(repo, capsys)
    assert code == 1
    assert "usage_pipeline_enabled = true differs from apis.tfvars (False)" in out
    path.write_text(text.replace("usage_pipeline_enabled = false", ""))
    code, out = run(repo, capsys)
    assert code == 1
    assert "no usage_pipeline_enabled setting" in out
    for env in ("dev", "prod"):
        for name in ("apis.tfvars", "onboarding.tfvars"):
            assert read_bool(REPO / "environments" / env / name, "usage_pipeline_enabled") is False


def test_bool_reader(tmp_path):
    path = tmp_path / "onboarding.tfvars"
    path.write_text("# deid_enabled = true in a comment does not count\ndeid_enabled = false\n")
    assert read_bool(path, "deid_enabled") is False
    path.write_text("deid_enabled   = true # on\n")
    assert read_bool(path, "deid_enabled") is True
    assert read_bool(tmp_path / "missing.tfvars", "deid_enabled") is None
    for env in ("dev", "prod"):
        for name in ("apis.tfvars", "onboarding.tfvars"):
            assert read_bool(REPO / "environments" / env / name, "deid_enabled") is False


# --------------------------------------------------------------------------------------------- kind (ADR-050)
FOUNDRY = (
    VALID.replace("app: staff-assistant\n", "app: staff-assistant-foundry\nkind: foundry-project\n")
    .replace("id-agent-sta-asst-dev-eus2", "proj-agent-sta-fdry-dev")
    .replace("11111111-1111-4111-8111-111111111111", "55555555-5555-4555-8555-555555555555")
)
NETWORK = (
    "network:\n  vnet_id: /subscriptions/22222222-2222-4222-8222-000000000001/resourceGroups/rg-agent-sta-dev-eus2/"
    "providers/Microsoft.Network/virtualNetworks/vnet-agent-sta-dev-eus2\n"
)


def switch_foundry(repo: Path, env: str = "dev", on: bool = False) -> None:
    """Set foundry_agents_enabled in both tfvars files of env, as the platform switch would."""
    for name in ("apis.tfvars", "onboarding.tfvars"):
        path = repo / "environments" / env / name
        text = path.read_text()
        path.write_text(
            text.replace(
                f"foundry_agents_enabled = {str(not on).lower()}", f"foundry_agents_enabled = {str(on).lower()}"
            )
        )


def test_a_foundry_project_without_network_passes_next_to_its_app(repo, capsys):
    assert "network:" not in FOUNDRY and "landing_zone: sta" in FOUNDRY and "kind: foundry-project" in FOUNDRY
    write(repo, "dev/staff-assistant.yaml")
    write(repo, "dev/staff-assistant-foundry.yaml", FOUNDRY)
    code, out = run(repo, capsys)
    assert code == 0, out


def test_a_foundry_project_needs_the_foundry_entrance(repo, capsys):
    switch_foundry(repo, on=False)
    write(repo, "dev/staff-assistant-foundry.yaml", FOUNDRY)
    code, out = run(repo, capsys)
    assert code == 1
    assert "kind: foundry-project needs the Foundry entrance, which is off in dev" in out
    assert "FAILED: 1 problem(s)" in out


def test_a_foundry_project_may_not_have_a_network_block_in_words(repo, capsys):
    write(repo, "dev/staff-assistant-foundry.yaml", FOUNDRY + NETWORK)
    code, out = run(repo, capsys)
    assert code == 1
    assert "network: an agent file has no network block" in out
    assert "a foundry-project's prompt agents call the public Foundry entrance" in out
    assert "should not be valid" not in out  # the schema's bare if/then error is not repeated
    assert "FAILED: 1 problem(s)" in out


# ADR-053: a Foundry project lives in its landing zone's Foundry account, and its one caller is the project.
def test_a_foundry_project_names_its_landing_zone_in_words(repo, capsys):
    write(repo, "dev/staff-assistant-foundry.yaml", FOUNDRY.replace("landing_zone: sta\n", ""))
    code, out = run(repo, capsys)
    assert code == 1
    assert "landing_zone: required" in out and "a foundry-project lives in its Foundry account" in out
    assert "is a required property" not in out
    assert "FAILED: 1 problem(s)" in out


@pytest.mark.parametrize(
    "callers",
    [
        "  - name: id-agent-sta-fdry-dev-eus2\n    object_id: 55555555-5555-4555-8555-555555555555\n",
        "  - name: proj-agent-wrt-fdry-dev\n    object_id: 55555555-5555-4555-8555-555555555555\n",
        "  - name: proj-agent-sta-fdry-prod\n    object_id: 55555555-5555-4555-8555-555555555555\n",
        "  - name: proj-agent-sta-fdry-dev\n    object_id: 55555555-5555-4555-8555-555555555555\n"
        "  - name: proj-agent-sta-wrt-dev\n    object_id: 66666666-6666-4666-8666-666666666666\n",
    ],
)
def test_a_foundry_projects_one_caller_is_its_project_in_words(repo, capsys, callers):
    text = FOUNDRY.replace(
        "  - name: proj-agent-sta-fdry-dev\n    object_id: 55555555-5555-4555-8555-555555555555\n", callers
    )
    assert text != FOUNDRY
    write(repo, "dev/staff-assistant-foundry.yaml", text)
    code, out = run(repo, capsys)
    assert code == 1
    assert "callers: a foundry-project has exactly one caller, its project proj-agent-sta-<agent code>-dev" in out
    assert "does not match" not in out and "is too long" not in out
    assert "FAILED: 1 problem(s)" in out


def test_key_generation_rolls_the_key_and_must_be_a_positive_integer(repo, capsys):
    write(repo, "dev/staff-assistant.yaml", VALID + "key_generation: 2\n")
    code, out = run(repo, capsys)
    assert code == 0, out
    for bad in ('"2"', "0", "1.5"):
        write(repo, "dev/staff-assistant.yaml", VALID + f"key_generation: {bad}\n")
        code, out = run(repo, capsys)
        assert code == 1 and "key_generation:" in out, bad


def test_an_app_may_not_have_a_network_block_in_words(repo, capsys):
    write(repo, "dev/staff-assistant.yaml", VALID + NETWORK)
    code, out = run(repo, capsys)
    assert code == 1
    assert "network: an agent file has no network block: the landing zone's own file" in out
    assert "should not be valid" not in out
    assert "FAILED: 1 problem(s)" in out


def test_an_app_needs_its_landing_zone_in_words(repo, capsys):
    write(repo, "dev/staff-assistant.yaml", VALID.replace("landing_zone: sta\n", ""))
    code, out = run(repo, capsys)
    assert code == 1
    assert "landing_zone: required (the workload code of the agent's landing zone" in out
    assert "'landing_zone' is a required property" not in out
    assert "FAILED: 1 problem(s)" in out


def test_an_unknown_kind_is_refused(repo, capsys):
    write(
        repo,
        "dev/staff-assistant.yaml",
        VALID.replace("app: staff-assistant\n", "app: staff-assistant\nkind: hosted-agent\n"),
    )
    code, out = run(repo, capsys)
    assert code == 1
    assert "kind: 'hosted-agent' is not one of ['app', 'foundry-project']" in out


@pytest.mark.parametrize(
    ("kind", "landing_zone", "network", "allowed"),
    [
        (None, True, False, True),
        (None, False, False, False),
        (None, True, True, False),
        ("app", True, False, True),
        ("app", False, False, False),
        ("app", True, True, False),
        ("foundry-project", False, False, False),
        ("foundry-project", True, False, True),
        ("foundry-project", False, True, False),
    ],
)
def test_the_schema_and_the_script_agree_on_kind_landing_zone_and_network(
    repo, capsys, kind, landing_zone, network, allowed
):
    doc = {
        "env": "dev",
        **({"kind": kind} if kind else {}),
        **({"landing_zone": "sta"} if landing_zone else {}),
        **({"network": {"vnet_id": "x"}} if network else {}),
    }
    schema = json.loads((REPO / "onboarding" / "schema.json").read_text(encoding="utf-8"))
    schema_allows = not [
        e
        for e in Draft202012Validator(schema).iter_errors(doc)
        if list(e.absolute_path) == [] and "allOf" in e.absolute_schema_path
    ]
    text = VALID if landing_zone else VALID.replace("landing_zone: sta\n", "")
    text += NETWORK if network else ""
    if kind:
        text = text.replace("app: staff-assistant\n", f"app: staff-assistant\nkind: {kind}\n")
    if kind == "foundry-project":  # its one caller is its project (ADR-053)
        text = text.replace("id-agent-sta-asst-dev-eus2", "proj-agent-sta-fdry-dev")
    write(repo, "dev/staff-assistant.yaml", text)
    code, out = run(repo, capsys)
    assert schema_allows == (code == 0) == allowed, out


def test_tfvars_must_agree_on_the_foundry_entrance_and_the_private_ranges(repo, capsys):
    path = repo / "environments" / "prod" / "onboarding.tfvars"
    text = path.read_text()
    path.write_text(text.replace("foundry_agents_enabled = true", "foundry_agents_enabled = false"))
    code, out = run(repo, capsys)
    assert code == 1
    assert "foundry_agents_enabled = false differs from apis.tfvars (True)" in out
    path.write_text(text.replace("foundry_agents_enabled = true", ""))
    code, out = run(repo, capsys)
    assert code == 1
    assert "no foundry_agents_enabled setting" in out
    path.write_text(text)
    block = repo / "environments" / "prod" / "landing-zone.tfvars"
    block_text = block.read_text()
    block.write_text(
        block_text.replace('allowed_app_address_space = "10.60.16.0/20"', 'allowed_app_address_space = "10.61.0.0/20"')
    )
    code, out = run(repo, capsys)
    assert code == 1
    assert "allowed_app_address_space 10.61.0.0/20 is not in apis.tfvars private_source_ranges ['10.60.16.0/20']" in out
    block.write_text(block_text.replace('allowed_app_address_space = "10.60.16.0/20"', ""))
    code, out = run(repo, capsys)
    assert code == 1
    assert "no allowed_app_address_space setting" in out


def test_the_foundry_entrance_is_on_in_both_environments_and_the_ranges_match():
    for env, block in (("dev", "10.60.0.0/20"), ("prod", "10.60.16.0/20")):
        for name in ("apis.tfvars", "onboarding.tfvars"):
            assert read_bool(REPO / "environments" / env / name, "foundry_agents_enabled") is True
        assert read_model_deployments(REPO / "environments" / env / "apis.tfvars", "private_source_ranges") == [block]
        assert read_string(REPO / "environments" / env / "landing-zone.tfvars", "allowed_app_address_space") == block
        assert read_string(REPO / "environments" / env / "onboarding.tfvars", "allowed_app_address_space") is None
