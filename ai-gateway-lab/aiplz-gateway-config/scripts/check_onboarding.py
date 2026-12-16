#!/usr/bin/env python3
"""Check the onboarding files before Terraform sees them (CI, and `make onboarding-check`).

    python3 scripts/check_onboarding.py onboarding

Rules (brief 5.11, guide page 08), per landing-zone file onboarding/<env>/landing-zones/<landing_zone>.yaml:
  - the file matches onboarding/landing-zone.schema.json; the file name is the landing zone, the folder the env;
  - no all-zero placeholder subscription in network.vnet_id; one VNet in one landing-zone file per env (two files
    would peer one VNet twice, aiplz-platform ADR-052).
Per agent file onboarding/<env>/<app>.yaml:
  - the file matches onboarding/schema.json (strict YAML 1.2: no duplicate keys, `yes` is not a boolean);
  - no network block for any kind (the landing zone's file attaches the VNet, ADR-052); every agent names its
    landing_zone; kind foundry-project needs the environment's Foundry entrance (foundry_agents_enabled, ADR-050) and
    has exactly one caller, its project proj-agent-<landing_zone>-<agent code>-<env>, whose gateway connection gets
    the key (ADR-053); said in words rather than as the schema's if/then error;
  - key_generation, when present, is a positive integer (raise it to roll the gateway key, ADR-053);
  - the named landing zone has its file in onboarding/<env>/landing-zones/ (so a landing-zone file cannot be removed
    while an agent names it), the same owner_group, and is on the agent's side of the PHI boundary:
    highly_confidential data only in a phi landing zone, every other classification only in a non-phi one (ADR-052);
  - the file name is the app (<app>.yaml) and the folder is the env (only dev and prod; only *.yaml files and the
    landing-zones/ folder);
  - the monthly quota is at least the per-minute limit;
  - no all-zero placeholder object ID or subscription (the example uses them on purpose);
  - every model is a deployment of the env (environments/<env>/apis.tfvars model_deployments), and
    environments/<env>/onboarding.tfvars lists the same deployments, which of them are Global deployments and,
    like apis.tfvars, whether the environment has the de-identification service (deid_enabled), the Foundry
    entrance (foundry_agents_enabled) and the usage pipeline (usage_pipeline_enabled, aiplz-platform ADR-051);
    environments/<env>/landing-zone.tfvars' allowed_app_address_space is one of apis.tfvars' private_source_ranges;
  - data_protection.pii_mode is one the data classification allows (ADR-048), said in words rather than as the
    schema's if/then error; detector deid only where the environment has de-identification, and the categories only
    de-identification finds (Hospital, Organization, Profession) only with it;
  - an object ID appears in one file per env only (the gateway would otherwise give the identity to two apps).
Warnings, not errors (ADR-048): a highly_confidential app (PHI) that lists a Global deployment (lab compromise), and
a highly_confidential app that masks with the language detector where de-identification is available.
onboarding/examples/*.yaml and examples/landing-zones/*.yaml are checked against their schemas (and the agent examples
against the deployments of their env and the example landing zones); placeholders are allowed.
Exit code 1 on any problem; warnings do not change it. Inside an Azure Pipelines job (TF_BUILD set) problems and
warnings are also reported as task issues.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

ENVIRONMENTS = ("dev", "prod")
EXAMPLES = "examples"
LANDING_ZONES = "landing-zones"  # onboarding/<env>/landing-zones/<landing_zone>.yaml (ADR-052)
ALLOWED_TOP_LEVEL = {*ENVIRONMENTS, EXAMPLES, "schema.json", "landing-zone.schema.json", "README.md"}
PLACEHOLDER_GUID = "00000000-0000-0000-0000-000000000000"
VNET_SUBSCRIPTION = re.compile(r"^/subscriptions/([^/]+)/")
LANDING_ZONE_NAME = re.compile(r"^[a-z][a-z0-9]{1,5}$")

# The data classification decides the PII mode (ADR-048; the same table as onboarding/schema.json's rules and
# modules/app-onboarding): the default first, then the modes an app may choose instead. detect forwards the original
# text to the model, so it is allowed in dev for any classification and in prod for highly_confidential only.
PII_MODES = {
    "public": ("block", "anonymize"),
    "general": ("block", "anonymize"),
    "confidential": ("anonymize", "block"),
    "highly_confidential": ("off", "anonymize", "block"),
}
PII_MODE_PATH = ["data_protection", "pii_mode"]
# Categories only the de-identification service reports (the deid detector, ADR-048).
DEID_ONLY_CATEGORIES = ("Hospital", "Organization", "Profession")
# Where the schema's rules (allOf, if/then) fail with a bare enum, const, `not`, required, maxItems or pattern error:
# check_kind (the file itself: no network, a landing_zone, a foundry-project's one caller) and check_data_protection
# report the same rules in words (a test keeps them in step). WORDED_ROOTS: every path under them (callers/<i>/name).
WORDED_PATHS = ([], ["data_protection"], PII_MODE_PATH, ["data_protection", "detector"])
WORDED_ROOTS = ("callers",)
KINDS = ("app", "foundry-project")
# The PHI boundary (ADR-052): which side of it a data classification puts an agent on.
PHI_CLASSIFICATIONS = ("highly_confidential",)
BOUNDARIES = ("phi", "non-phi")


@dataclass
class EnvSettings:
    """What environments/<env>/*.tfvars say about one environment (None: not stated)."""

    deployments: list[str] | None = None
    global_deployments: list[str] | None = None
    deid_enabled: bool | None = None
    foundry_enabled: bool | None = None


class StrictLoader(yaml.SafeLoader):
    """YAML 1.2 core scalars and no duplicate keys.

    PyYAML implements YAML 1.1, where `500_000` is a number and `2024-10-21` a date; Terraform's yamldecode reads both
    as strings, and so does this loader. `yes`, `no`, `on` and `off` stay strings here, while yamldecode reads them as
    booleans: the schema refuses `prompt_shields: yes` (stricter than Terraform), and stacks/onboarding reads an
    unquoted `pii_mode: off` (false to yamldecode) as the mode off, so both accept it.
    """


StrictLoader.yaml_implicit_resolvers = {
    first: [
        (tag, rx)
        for tag, rx in resolvers
        if tag
        not in {
            "tag:yaml.org,2002:bool",
            "tag:yaml.org,2002:int",
            "tag:yaml.org,2002:float",
            "tag:yaml.org,2002:timestamp",
        }
    ]
    for first, resolvers in yaml.SafeLoader.yaml_implicit_resolvers.items()
}
StrictLoader.add_implicit_resolver(
    "tag:yaml.org,2002:bool", re.compile(r"^(?:true|True|TRUE|false|False|FALSE)$"), list("tTfF")
)
StrictLoader.add_implicit_resolver("tag:yaml.org,2002:int", re.compile(r"^[-+]?[0-9]+$"), list("-+0123456789"))
StrictLoader.add_implicit_resolver(
    "tag:yaml.org,2002:float",
    re.compile(r"^[-+]?(?:\.[0-9]+|[0-9]+(?:\.[0-9]*)?)(?:[eE][-+]?[0-9]+)?$"),
    list("-+.0123456789"),
)


def _mapping_without_duplicates(loader: StrictLoader, node: yaml.MappingNode, deep: bool = False) -> dict:
    keys = [loader.construct_object(key, deep=deep) for key, _ in node.value]
    duplicates = sorted({str(k) for k in keys if keys.count(k) > 1})
    if duplicates:
        raise yaml.constructor.ConstructorError(
            None, None, f"duplicate key(s) {', '.join(duplicates)}", node.start_mark
        )
    return loader.construct_mapping(node, deep=deep)


StrictLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _mapping_without_duplicates)


@dataclass
class Report:
    root: Path
    problems: list[tuple[Path, str]] = field(default_factory=list)
    warnings: list[tuple[Path, str]] = field(default_factory=list)
    checked: int = 0
    landing_zones: int = 0

    def add(self, path: Path, message: str) -> None:
        self.problems.append((path, message))

    def warn(self, path: Path, message: str) -> None:
        self.warnings.append((path, message))

    def print(self) -> None:
        in_pipeline = bool(os.environ.get("TF_BUILD"))
        for kind, entries in (("warning", self.warnings), ("error", self.problems)):
            for path, message in entries:
                shown = _relative(path, self.root.parent)
                print(f"{shown}: {'WARNING: ' if kind == 'warning' else ''}{message}", file=sys.stderr)
                if in_pipeline:
                    print(f"##vso[task.logissue type={kind};sourcepath={shown}]{message}")
        warned = f", {len(self.warnings)} warning(s)" if self.warnings else ""
        files = f"{self.checked} onboarding file(s) and {self.landing_zones} landing-zone file(s)"
        if self.problems:
            print(f"FAILED: {len(self.problems)} problem(s) in {files}{warned}.", file=sys.stderr)
        else:
            print(f"OK: {files} checked{warned}.")


def _relative(path: Path, base: Path) -> str:
    try:
        return path.resolve().relative_to(base.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def read_model_deployments(tfvars: Path, name: str = "model_deployments") -> list[str] | None:
    """A list of quoted names in a tfvars file (model_deployments unless named), or None when absent."""
    if not tfvars.is_file():
        return None
    pattern = re.compile(rf"^\s*{re.escape(name)}\s*=\s*\[(?P<body>[^\]]*)\]", re.MULTILINE)
    match = pattern.search(tfvars.read_text(encoding="utf-8"))
    return re.findall(r'"([^"]+)"', match["body"]) if match else None


def read_bool(tfvars: Path, name: str) -> bool | None:
    """A true/false setting of a tfvars file, or None when absent."""
    if not tfvars.is_file():
        return None
    match = re.search(rf"^\s*{re.escape(name)}\s*=\s*(true|false)\b", tfvars.read_text(encoding="utf-8"), re.MULTILINE)
    return match[1] == "true" if match else None


def read_string(tfvars: Path, name: str) -> str | None:
    """A quoted string setting of a tfvars file, or None when absent."""
    if not tfvars.is_file():
        return None
    match = re.search(rf'^\s*{re.escape(name)}\s*=\s*"([^"]*)"', tfvars.read_text(encoding="utf-8"), re.MULTILINE)
    return match[1] if match else None


def check_kind(path: Path, doc: dict, settings: EnvSettings, report: Report, *, example: bool = False) -> None:
    """kind, landing_zone and network, in words (the schema says the same with bare if/then errors; ADR-050, ADR-052).

    Examples show the format whatever the environment's switch says, so only real files need the Foundry entrance.
    """
    kind, env = doc.get("kind", "app"), doc.get("env")
    if "network" in doc:
        report.add(
            path,
            "network: an agent file has no network block: the landing zone's own file "
            f"(onboarding/{env}/{LANDING_ZONES}/<landing_zone>.yaml) attaches its VNet, once for all its agents"
            + (
                "; a foundry-project's prompt agents call the public Foundry entrance from Microsoft's managed agent "
                "inference plane (ADR-050)"
                if kind == "foundry-project"
                else ""
            )
            + " (ADR-052)",
        )
    if kind == "foundry-project":
        if settings.foundry_enabled is False and not example:
            report.add(
                path,
                f"kind: foundry-project needs the Foundry entrance, which is off in {env} (foundry_agents_enabled in "
                f"environments/{env}/onboarding.tfvars and the platform's gateway.tfvars; ADR-050)",
            )
        callers = doc.get("callers") if isinstance(doc.get("callers"), list) else []
        zone = doc.get("landing_zone")
        named = isinstance(zone, str) and LANDING_ZONE_NAME.match(zone) is not None
        # Without a well-formed landing_zone (reported on its own) any landing zone code will do here.
        zone_pattern = re.escape(zone) if named else "[a-z][a-z0-9]{1,5}"
        zone = zone if named else "<landing_zone>"
        project = re.compile(rf"^proj-agent-{zone_pattern}-[a-z][a-z0-9]{{1,7}}-{re.escape(str(env))}$")
        if len(callers) != 1 or not (isinstance(callers[0], dict) and project.match(str(callers[0].get("name", "")))):
            report.add(
                path,
                f"callers: a foundry-project has exactly one caller, its project proj-agent-{zone}-<agent code>-{env} "
                "with the project's managed identity object ID: its gateway connection gets the key (ADR-053)",
            )
    if "landing_zone" not in doc:
        report.add(
            path,
            "landing_zone: required (the workload code of the agent's landing zone, whose own file "
            f"onboarding/{env}/{LANDING_ZONES}/<landing_zone>.yaml attaches the network"
            + (
                "; a foundry-project lives in its Foundry account, where its gateway connection is written, ADR-053"
                if kind == "foundry-project"
                else ""
            )
            + "; ADR-052)",
        )


def check_landing_zone_reference(
    path: Path, doc: dict, landing_zones: dict[str, dict], folder: str, report: Report
) -> None:
    """The workload's boundaries (ADR-052): the named landing zone exists, has the agent's owner and its PHI side."""
    name = doc.get("landing_zone")
    if not isinstance(name, str) or not LANDING_ZONE_NAME.match(name):
        return  # absent (the kind rule) or malformed (the schema) is reported elsewhere
    zone = landing_zones.get(name)
    if zone is None:
        report.add(
            path,
            f"landing_zone: {name} has no file {folder}/{LANDING_ZONES}/{name}.yaml: attach the landing zone first "
            "(its own file), and keep that file while any agent names it (ADR-052)",
        )
        return
    owner, zone_owner = doc.get("owner_group"), zone.get("owner_group")
    if isinstance(owner, str) and isinstance(zone_owner, str) and owner != zone_owner:
        report.add(
            path,
            f"owner_group: {owner} differs from landing zone {name}'s {zone_owner}: one workload, one owner; another "
            "team's agent gets its own landing zone (ADR-052)",
        )
    protection = doc.get("data_protection") if isinstance(doc.get("data_protection"), dict) else {}
    classification, boundary = protection.get("data_classification"), zone.get("data_boundary")
    if isinstance(classification, str) and classification in PII_MODES and boundary in BOUNDARIES:
        side = "phi" if classification in PHI_CLASSIFICATIONS else "non-phi"
        if side != boundary:
            report.add(
                path,
                f"data_protection/data_classification: {classification} data may not run in landing zone {name}, whose "
                f"data_boundary is {boundary}: highly_confidential agents (PHI) belong in a phi landing zone, every "
                "other classification in a non-phi one; PHI and non-PHI agents never share a landing zone (ADR-052)",
            )


def allowed_pii_modes(classification: str, env: str | None) -> list[str]:
    """The modes an app of this classification may use in env, its default first."""
    detect = env == "dev" or classification == "highly_confidential"
    return [*PII_MODES[classification], *(["detect"] if detect else [])]


def check_data_protection(path: Path, doc: dict, settings: EnvSettings, report: Report) -> None:
    """The classification and detector rules, in words (the schema says the same with bare if/then errors)."""
    protection = doc.get("data_protection") if isinstance(doc.get("data_protection"), dict) else {}
    classification, mode, env = protection.get("data_classification"), protection.get("pii_mode"), doc.get("env")
    detector = protection.get("detector", "language")
    extra = protection.get("extra_categories") if isinstance(protection.get("extra_categories"), list) else []

    deid_only = [c for c in DEID_ONLY_CATEGORIES if c in extra]
    if deid_only and detector != "deid":
        report.add(
            path,
            f"data_protection/extra_categories: {', '.join(deid_only)} are found by the de-identification service "
            "only: they need detector: deid (ADR-048)",
        )
    if detector == "deid" and settings.deid_enabled is False:
        report.add(
            path,
            f"data_protection/detector: deid needs the de-identification service, which is off in {env} "
            f"(deid_enabled in environments/{env}/onboarding.tfvars and the platform's tfvars; ADR-048)",
        )

    if not isinstance(classification, str) or classification not in PII_MODES:
        return  # the schema reports a missing or unknown classification

    allowed = allowed_pii_modes(classification, env)
    if isinstance(mode, str) and mode in {"anonymize", "block", "detect", "off"} and mode not in allowed:
        reason = "detect forwards the original text, so prod allows it for highly_confidential data only; "
        report.add(
            path,
            f"{'/'.join(PII_MODE_PATH)}: {mode} is not allowed for {classification} data in {env}: "
            f"{reason if mode == 'detect' else ''}allowed {', '.join(allowed)} (default {allowed[0]}; ADR-048)",
        )

    effective_mode = mode if isinstance(mode, str) else allowed[0]
    if (
        classification == "highly_confidential"
        and effective_mode != "off"
        and detector != "deid"
        and settings.deid_enabled
    ):
        report.warn(
            path,
            f"highly_confidential data is checked with the language detector although {env} has the de-identification "
            "service: detector: deid finds the 18 HIPAA identifiers, Language only common personal data (ADR-048)",
        )

    models = doc.get("models") if isinstance(doc.get("models"), list) else []
    global_models = [m for m in models if m in (settings.global_deployments or [])]
    if classification == "highly_confidential" and global_models:
        report.warn(
            path,
            f"models {global_models} are Global deployments: a Global deployment may process prompts in any Azure "
            "region, so production PHI belongs on Data Zone or regional deployments (lab compromise "
            "'PHI apps on Global deployments', ADR-048)",
        )


def load_yaml(path: Path, report: Report) -> dict | None:
    try:
        doc = yaml.load(path.read_text(encoding="utf-8"), Loader=StrictLoader)  # noqa: S506 - StrictLoader is a SafeLoader
    except yaml.YAMLError as err:
        report.add(path, f"not valid YAML: {err}".replace("\n", " "))
        return None
    if not isinstance(doc, dict):
        report.add(path, "must be a YAML mapping")
        return None
    return doc


def check_file(
    path: Path,
    env: str,
    doc: dict,
    validator: Draft202012Validator,
    settings: EnvSettings,
    landing_zones: dict[str, dict],
    report: Report,
    *,
    example: bool,
) -> None:
    for error in sorted(validator.iter_errors(doc), key=lambda e: list(e.absolute_path)):
        path_parts = list(error.absolute_path)
        worded = path_parts in WORDED_PATHS or (bool(path_parts) and path_parts[0] in WORDED_ROOTS)
        if worded and "allOf" in error.absolute_schema_path:
            continue
        where = "/".join(str(p) for p in error.absolute_path) or "(file)"
        report.add(path, f"{where}: {error.message}")
    check_kind(path, doc, settings, report, example=example)
    check_landing_zone_reference(path, doc, landing_zones, f"onboarding/{EXAMPLES if example else env}", report)
    check_data_protection(path, doc, settings, report)

    if doc.get("app") != path.stem:
        report.add(path, f"app must equal the file name: expected {path.stem!r}, found {doc.get('app')!r}")
    if not example and doc.get("env") != env:
        report.add(path, f"env must equal the folder: expected {env!r}, found {doc.get('env')!r}")

    limits = doc.get("limits") if isinstance(doc.get("limits"), dict) else {}
    per_minute, per_month = limits.get("tokens_per_minute"), limits.get("tokens_per_month")
    if isinstance(per_minute, int) and isinstance(per_month, int) and per_month < per_minute:
        report.add(path, f"limits: tokens_per_month ({per_month}) must be at least tokens_per_minute ({per_minute})")

    if not example:
        callers = doc.get("callers") if isinstance(doc.get("callers"), list) else []
        if any(isinstance(c, dict) and c.get("object_id") == PLACEHOLDER_GUID for c in callers):
            report.add(path, "callers: replace the placeholder object ID with the identity's object (principal) ID")

    models = doc.get("models") if isinstance(doc.get("models"), list) else []
    if settings.deployments is not None:
        unknown = [m for m in models if m not in settings.deployments]
        if unknown:
            report.add(
                path,
                f"models {unknown} are not deployments of {doc.get('env') if example else env} "
                f"(environments/<env>/apis.tfvars: {settings.deployments})",
            )


def check_landing_zone_file(
    path: Path, env: str, doc: dict, validator: Draft202012Validator, report: Report, *, example: bool
) -> None:
    """One landing-zone file: its schema, file name = landing_zone, folder = env, no placeholder subscription."""
    for error in sorted(validator.iter_errors(doc), key=lambda e: list(e.absolute_path)):
        where = "/".join(str(p) for p in error.absolute_path) or "(file)"
        report.add(path, f"{where}: {error.message}")
    if doc.get("landing_zone") != path.stem:
        report.add(
            path, f"landing_zone must equal the file name: expected {path.stem!r}, found {doc.get('landing_zone')!r}"
        )
    if not example and doc.get("env") != env:
        report.add(path, f"env must equal the folder: expected {env!r}, found {doc.get('env')!r}")
    if not example:
        vnet_id = (doc.get("network") or {}).get("vnet_id", "") if isinstance(doc.get("network"), dict) else ""
        match = VNET_SUBSCRIPTION.match(vnet_id if isinstance(vnet_id, str) else "")
        if match and match[1] == PLACEHOLDER_GUID:
            report.add(
                path, "network.vnet_id: replace the placeholder subscription with the landing zone VNet's real ID"
            )


def load_landing_zones(
    folder: Path, env: str, validator: Draft202012Validator, report: Report, *, example: bool
) -> dict[str, dict]:
    """The landing-zone files of one folder by name, each checked; one VNet in one file only (ADR-052)."""
    zones: dict[str, dict] = {}
    if not folder.is_dir():
        return zones
    vnets: dict[str, list[str]] = defaultdict(list)
    for path in sorted(folder.iterdir()):
        if path.name == ".gitkeep":
            continue
        if path.suffix != ".yaml" or not path.is_file():
            report.add(
                path, f"only <landing_zone>.yaml files belong in {LANDING_ZONES}/ (the pipelines read *.yaml only)"
            )
            continue
        report.landing_zones += 1
        doc = load_yaml(path, report)
        if doc is None:
            continue
        check_landing_zone_file(path, env, doc, validator, report, example=example)
        zones[path.stem] = doc
        vnet_id = (doc.get("network") or {}).get("vnet_id") if isinstance(doc.get("network"), dict) else None
        if isinstance(vnet_id, str):
            vnets[vnet_id.lower()].append(path.stem)
    for vnet_id, names in sorted(vnets.items()):
        if len(names) > 1:
            report.add(
                folder,
                f"VNet {vnet_id} is named by more than one landing-zone file: {', '.join(names)} (one VNet is attached "
                "once, by one landing-zone file; ADR-052)",
            )
    return zones


def check(
    root: Path, environments_dir: Path, schema_path: Path, landing_zone_schema_path: Path | None = None
) -> Report:
    report = Report(root=root)
    validator = Draft202012Validator(json.loads(schema_path.read_text(encoding="utf-8")))
    landing_zone_schema_path = landing_zone_schema_path or schema_path.with_name("landing-zone.schema.json")
    lz_validator = Draft202012Validator(json.loads(landing_zone_schema_path.read_text(encoding="utf-8")))

    settings: dict[str, EnvSettings] = {}
    for env in ENVIRONMENTS:
        tfvars, apis_tfvars = environments_dir / env / "onboarding.tfvars", environments_dir / env / "apis.tfvars"
        apis = read_model_deployments(apis_tfvars)
        onboarding = read_model_deployments(tfvars)
        global_models = read_model_deployments(tfvars, "global_model_deployments")
        deid, apis_deid = read_bool(tfvars, "deid_enabled"), read_bool(apis_tfvars, "deid_enabled")
        foundry, apis_foundry = (
            read_bool(tfvars, "foundry_agents_enabled"),
            read_bool(apis_tfvars, "foundry_agents_enabled"),
        )
        usage, apis_usage = (
            read_bool(tfvars, "usage_pipeline_enabled"),
            read_bool(apis_tfvars, "usage_pipeline_enabled"),
        )
        landing_zone_tfvars = environments_dir / env / "landing-zone.tfvars"
        ranges, block = (
            read_model_deployments(apis_tfvars, "private_source_ranges"),
            read_string(landing_zone_tfvars, "allowed_app_address_space"),
        )
        if apis is None:
            report.add(apis_tfvars, "no model_deployments list")
        elif onboarding is not None and sorted(onboarding) != sorted(apis):
            report.add(tfvars, f"model_deployments {onboarding} differs from apis.tfvars {apis}")
        if tfvars.is_file() and global_models is None:
            report.add(tfvars, "no global_model_deployments list (the Global deployments among model_deployments)")
        elif global_models and apis is not None and not set(global_models) <= set(apis):
            report.add(tfvars, f"global_model_deployments {global_models} must be deployments of apis.tfvars {apis}")
        if tfvars.is_file() and deid is None:
            report.add(tfvars, "no deid_enabled setting (true when the platform runs the de-identification service)")
        elif apis_tfvars.is_file() and deid is not None and apis_deid != deid:
            report.add(tfvars, f"deid_enabled = {str(deid).lower()} differs from apis.tfvars ({apis_deid})")
        if tfvars.is_file() and foundry is None:
            report.add(tfvars, "no foundry_agents_enabled setting (true when the gateway has the Foundry entrance)")
        elif apis_tfvars.is_file() and foundry is not None and apis_foundry != foundry:
            report.add(
                tfvars, f"foundry_agents_enabled = {str(foundry).lower()} differs from apis.tfvars ({apis_foundry})"
            )
        # Both stacks render the usage event (the API policy and the app fragments' refusal): one switch for both.
        if tfvars.is_file() and usage is None:
            report.add(tfvars, "no usage_pipeline_enabled setting (true when the platform runs the usage pipeline)")
        elif apis_tfvars.is_file() and usage is not None and apis_usage != usage:
            report.add(tfvars, f"usage_pipeline_enabled = {str(usage).lower()} differs from apis.tfvars ({apis_usage})")
        if apis_tfvars.is_file() and not ranges:
            report.add(apis_tfvars, "no private_source_ranges list (the address block /openai admits)")
        elif landing_zone_tfvars.is_file() and block is None:
            report.add(
                landing_zone_tfvars, "no allowed_app_address_space setting (the block every landing zone lies in)"
            )
        elif ranges and block is not None and block not in ranges:
            report.add(
                landing_zone_tfvars,
                f"allowed_app_address_space {block} is not in apis.tfvars private_source_ranges {ranges}",
            )
        settings[env] = EnvSettings(
            deployments=apis, global_deployments=global_models, deid_enabled=deid, foundry_enabled=foundry
        )

    for entry in sorted(root.iterdir()):
        if entry.name.startswith(".") or entry.name in ALLOWED_TOP_LEVEL:
            continue
        allowed = f"{', '.join(ENVIRONMENTS)}, {EXAMPLES}, schema.json and landing-zone.schema.json"
        report.add(entry, f"unexpected entry: onboarding/ holds only {allowed}")

    for env in ENVIRONMENTS:
        folder = root / env
        if not folder.is_dir():
            continue
        landing_zones = load_landing_zones(folder / LANDING_ZONES, env, lz_validator, report, example=False)
        owners: dict[str, list[str]] = defaultdict(list)
        for path in sorted(folder.iterdir()):
            if path.name in (".gitkeep", LANDING_ZONES):
                continue
            if path.suffix != ".yaml" or not path.is_file():
                report.add(
                    path,
                    f"only <app>.yaml files and the {LANDING_ZONES}/ folder belong here "
                    "(the pipelines read *.yaml only)",
                )
                continue
            report.checked += 1
            doc = load_yaml(path, report)
            if doc is None:
                continue
            check_file(path, env, doc, validator, settings[env], landing_zones, report, example=False)
            for caller in doc.get("callers") or []:
                if isinstance(caller, dict) and isinstance(caller.get("object_id"), str):
                    owners[caller["object_id"].lower()].append(path.stem)
        for object_id, apps in sorted(owners.items()):
            if len(apps) > 1:
                report.add(folder, f"object ID {object_id} appears in more than one file: {', '.join(apps)}")

    examples = root / EXAMPLES
    if examples.is_dir():
        landing_zones = load_landing_zones(examples / LANDING_ZONES, "", lz_validator, report, example=True)
        for path in sorted(examples.glob("*.yaml")):
            report.checked += 1
            doc = load_yaml(path, report)
            if doc is not None:
                env = doc.get("env") if doc.get("env") in ENVIRONMENTS else None
                check_file(
                    path,
                    env or "",
                    doc,
                    validator,
                    settings.get(env) or EnvSettings(),
                    landing_zones,
                    report,
                    example=True,
                )
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check onboarding/<env>/<app>.yaml and landing-zones/*.yaml files.")
    parser.add_argument("onboarding", type=Path, nargs="?", default=Path("onboarding"), help="the onboarding folder")
    parser.add_argument("--environments", type=Path, help="environments folder (default: <onboarding>/../environments)")
    parser.add_argument("--schema", type=Path, help="JSON schema (default: <onboarding>/schema.json)")
    parser.add_argument(
        "--landing-zone-schema", type=Path, help="JSON schema (default: <onboarding>/landing-zone.schema.json)"
    )
    args = parser.parse_args(argv)

    root = args.onboarding
    if not root.is_dir():
        print(f"{root}: not a folder", file=sys.stderr)
        return 1
    report = check(
        root,
        args.environments or root.parent / "environments",
        args.schema or root / "schema.json",
        args.landing_zone_schema or root / "landing-zone.schema.json",
    )
    report.print()
    return 1 if report.problems else 0


if __name__ == "__main__":
    sys.exit(main())
