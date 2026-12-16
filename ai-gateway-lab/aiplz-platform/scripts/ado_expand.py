"""Expand Azure DevOps YAML templates offline, so tests can check the stage graph a run would get.

A small, strict subset of Azure Pipelines' compile-time template language: `${{ }}` expressions (parameters, each
variables, the functions the lab's YAML uses), conditional insertion (`if`, `elseif`, `else`), `each` over lists and
mappings, and `template:` references (relative paths and path@alias). Runtime syntax (`$( )`, `$[ ]`, conditions) is
left as text. Anything outside the subset raises ExpandError, so a test fails instead of passing silently.

Repository aliases resolve through the pipeline's own `resources.repositories`: `name: <project>/<repository>` (the
agent projects name ai-platform/aiplz-platform across projects, ADR-047) maps the alias to the local folder
<repository>. `resources.pipelines` are checked too: downloads and `Resources.TriggeringAlias` conditions must name a
declared pipeline resource, and a deployment job must name its downloads, because one without a download step gets
every artifact of every pipeline resource (Learn, "Deployment jobs", deploy hook).
Used by check_pipelines.py --expand and scripts/tests/test_pipeline_graph.py. Needs PyYAML.
"""

from __future__ import annotations

import itertools
import re
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field
from pathlib import Path

import yaml

ALIASES = {"platform": "aiplz-platform", "gwcfg": "aiplz-gateway-config", "agent": "agent-staff-assistant"}
KINDS = ("stages", "jobs", "steps", "variables")
DIRECTIVE = re.compile(r"^\$\{\{\s*(if|elseif|else|each)\b(.*?)\}\}$", re.DOTALL)
WHOLE = re.compile(r"^\$\{\{(.*)\}\}$", re.DOTALL)
INLINE = re.compile(r"\$\{\{(.*?)\}\}", re.DOTALL)
TOKEN = re.compile(r"\s*(?:(?P<str>'(?:[^']|'')*')|(?P<num>-?\d+(?:\.\d+)?)|(?P<id>[A-Za-z_][A-Za-z0-9_-]*)|(?P<op>[(),.\[\]]))")


class ExpandError(ValueError):
    pass


# ------------------------------------------------------------------------------------------------ expressions
def tokenize(text: str) -> list[tuple[str, str]]:
    tokens, pos = [], 0
    text = text.strip()
    while pos < len(text):
        match = TOKEN.match(text, pos)
        if not match or match.end() == pos:
            raise ExpandError(f"cannot parse expression near {text[pos:]!r}")
        kind = match.lastgroup or ""
        tokens.append((kind, match.group(kind)))
        pos = match.end()
        while pos < len(text) and text[pos].isspace():
            pos += 1
    return tokens


def to_text(value: object) -> str:
    if isinstance(value, bool):
        return "True" if value else "False"  # how Azure Pipelines renders a boolean in a string
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def truthy(value: object) -> bool:
    if isinstance(value, str):
        return value != "" and value.lower() != "false"
    return bool(value)


def equal(a: object, b: object) -> bool:
    if isinstance(a, bool) or isinstance(b, bool):
        return to_text(a).lower() == to_text(b).lower()
    if isinstance(a, int | float) and isinstance(b, int | float):
        return a == b
    return to_text(a).lower() == to_text(b).lower()


def call(name: str, args: list[object]) -> object:
    lname = name.lower()
    if lname == "and":
        return all(truthy(a) for a in args)
    if lname == "or":
        return any(truthy(a) for a in args)
    if lname == "not":
        return not truthy(args[0])
    if lname == "eq":
        return equal(args[0], args[1])
    if lname == "ne":
        return not equal(args[0], args[1])
    if lname == "in":
        return any(equal(args[0], a) for a in args[1:])
    if lname == "notin":
        return not any(equal(args[0], a) for a in args[1:])
    if lname == "coalesce":
        return next((a for a in args if a not in (None, "")), None)
    if lname == "format":
        text = to_text(args[0])
        for i, a in enumerate(args[1:]):
            text = text.replace("{" + str(i) + "}", to_text(a))
        return text
    if lname == "join":
        return to_text(args[0]).join(to_text(a) for a in (args[1] or []))
    if lname == "lower":
        return to_text(args[0]).lower()
    if lname == "upper":
        return to_text(args[0]).upper()
    if lname == "replace":
        return to_text(args[0]).replace(to_text(args[1]), to_text(args[2]))
    if lname == "length":
        return len(args[0] or [])
    if lname == "startswith":
        return to_text(args[0]).lower().startswith(to_text(args[1]).lower())
    if lname == "endswith":
        return to_text(args[0]).lower().endswith(to_text(args[1]).lower())
    if lname == "contains":
        return to_text(args[1]).lower() in to_text(args[0]).lower()
    raise ExpandError(f"function {name}() is not supported by the expander")


class Parser:
    def __init__(self, text: str, scope: Mapping[str, object]) -> None:
        self.tokens = tokenize(text)
        self.pos = 0
        self.scope = scope

    def peek(self) -> tuple[str, str] | None:
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def take(self, value: str | None = None) -> tuple[str, str]:
        token = self.peek()
        if token is None or (value is not None and token[1] != value):
            raise ExpandError(f"expected {value!r} in expression, got {token!r}")
        self.pos += 1
        return token

    def parse(self) -> object:
        value = self.expression()
        if self.peek() is not None:
            raise ExpandError(f"unexpected {self.peek()!r} in expression")
        return value

    def expression(self) -> object:
        kind, text = self.take()
        if kind == "str":
            return text[1:-1].replace("''", "'")
        if kind == "num":
            return float(text) if "." in text else int(text)
        if kind != "id":
            raise ExpandError(f"unexpected {text!r} in expression")
        if text in ("true", "false"):
            return text == "true"
        if text == "null":
            return None
        if self.peek() == ("op", "("):
            self.take("(")
            args: list[object] = []
            while self.peek() != ("op", ")"):
                args.append(self.expression())
                if self.peek() == ("op", ","):
                    self.take(",")
            self.take(")")
            return call(text, args)
        if text not in self.scope:
            raise ExpandError(f"unknown name {text!r} in expression")
        value = self.scope[text]
        while self.peek() in (("op", "."), ("op", "[")):
            if self.take()[1] == ".":
                key = self.take()[1]
            else:
                key = to_text(self.expression())
                self.take("]")
            value = value.get(key) if isinstance(value, Mapping) else None
        return value


def evaluate(text: str, scope: Mapping[str, object]) -> object:
    return Parser(text, scope).parse()


def substitute(value: str, scope: Mapping[str, object]) -> object:
    whole = WHOLE.match(value.strip())
    if whole and "${{" not in whole.group(1):
        return evaluate(whole.group(1), scope)
    return INLINE.sub(lambda m: to_text(evaluate(m.group(1), scope)), value)


# ------------------------------------------------------------------------------------------------ templates
@dataclass(slots=True)
class Context:
    file: Path
    repository: Path
    repositories: dict[str, Path]
    scope: dict[str, object]
    used_templates: list[Path] = field(default_factory=list)
    aliases: dict[str, str] = field(default_factory=lambda: dict(ALIASES))

    def child(self, **values: object) -> Context:
        return Context(self.file, self.repository, self.repositories, {**self.scope, **values}, self.used_templates, self.aliases)


def load(path: Path) -> dict:
    from check_pipelines import UniqueKeyLoader

    with path.open(encoding="utf-8") as handle:
        document = yaml.load(handle, Loader=UniqueKeyLoader)  # noqa: S506 (a SafeLoader subclass)
    if not isinstance(document, dict):
        raise ExpandError(f"{path}: not a mapping")
    return document


def repository_aliases(document: Mapping) -> dict[str, str]:
    """Alias -> repository (folder) name: the lab's defaults, overridden by the pipeline's resources.repositories.
    A git `name` may carry a project (`ai-platform/aiplz-platform`); the repository is the part after the slash."""
    aliases = dict(ALIASES)
    for item in (document.get("resources") or {}).get("repositories") or []:
        if isinstance(item, Mapping) and item.get("repository") and item.get("name"):
            aliases[str(item["repository"])] = str(item["name"]).rsplit("/", 1)[-1]
    return aliases


def resolve(reference: str, ctx: Context) -> tuple[Path, Path]:
    if "@" in reference:
        relative, alias = reference.rsplit("@", 1)
        if alias == "self":
            root = ctx.repositories["self"]
        elif alias in ctx.aliases and ctx.aliases[alias] in ctx.repositories:
            root = ctx.repositories[ctx.aliases[alias]]
        else:
            raise ExpandError(f"repository @{alias} is not available")
        return root / relative, root
    return ctx.file.parent / reference, ctx.repository


def bind(declared: list, passed: Mapping[str, object], where: str) -> dict[str, object]:
    values: dict[str, object] = {}
    names = set()
    for item in declared or []:
        name = item["name"]
        names.add(name)
        if name in passed:
            values[name] = passed[name]
        elif "default" in item:
            values[name] = item["default"]
        else:
            raise ExpandError(f"{where}: required parameter {name!r} not passed")
        allowed = item.get("values")
        if allowed is not None and not any(equal(values[name], v) for v in allowed):
            raise ExpandError(f"{where}: {name}={values[name]!r} not in {allowed}")
        kind = item.get("type", "string")
        if kind == "boolean" and isinstance(values[name], str):
            values[name] = values[name].lower() == "true"
        if kind == "number" and isinstance(values[name], str):
            values[name] = float(values[name]) if "." in values[name] else int(values[name])
    unknown = set(passed) - names
    if unknown:
        raise ExpandError(f"{where}: unknown parameters {sorted(unknown)}")
    return values


def insert_template(item: Mapping, ctx: Context, kind: str) -> list:
    path, root = resolve(str(expand(item["template"], ctx)), ctx)
    path = path.resolve()
    ctx.used_templates.append(path)
    document = load(path)
    passed = expand(item.get("parameters") or {}, ctx)
    params = bind(document.get("parameters") or [], passed, str(path))
    if kind not in document:
        raise ExpandError(f"{path} is not a {kind} template")
    child = Context(path, root, ctx.repositories, {"parameters": params}, ctx.used_templates, ctx.aliases)
    result = expand(document[kind], child, kind)
    return result if isinstance(result, list) else []


def expand_sequence(items: list, ctx: Context, kind: str | None) -> list:
    out: list = []
    previous: bool | None = None
    for item in items:
        if isinstance(item, dict) and len(item) == 1:
            key = next(iter(item))
            match = DIRECTIVE.match(key) if isinstance(key, str) else None
            if match:
                previous = splice(match, item[key], ctx, kind, previous, out)
                continue
        previous = None
        if isinstance(item, dict) and "template" in item and kind in KINDS:
            out.extend(insert_template(item, ctx, kind))
            continue
        out.append(expand(item, ctx, kind))
    return out


def splice(match: re.Match, body: object, ctx: Context, kind: str | None, previous: bool | None, out: list) -> bool | None:
    word, rest = match.group(1), match.group(2).strip()
    if word == "each":
        name, _, source = rest.partition(" in ")
        values = evaluate(source, ctx.scope)
        pairs = values.items() if isinstance(values, Mapping) else (values or [])
        for value in pairs:
            bound = {"key": value[0], "value": value[1]} if isinstance(values, Mapping) else value
            out.extend(expand_sequence(body if isinstance(body, list) else [body], ctx.child(**{name.strip(): bound}), kind))
        return None
    take = branch(word, rest, ctx, previous)
    if take:
        out.extend(expand_sequence(body if isinstance(body, list) else [body], ctx, kind))
    return previous_after(word, take, previous)


def branch(word: str, rest: str, ctx: Context, previous: bool | None) -> bool:
    if word == "if":
        return truthy(evaluate(rest, ctx.scope))
    if previous is None:
        raise ExpandError(f"${{{{ {word} }}}} without a preceding if")
    if previous:
        return False
    return True if word == "else" else truthy(evaluate(rest, ctx.scope))


def previous_after(word: str, take: bool, previous: bool | None) -> bool | None:
    if word == "else":
        return None
    return take or bool(previous and word != "if")


def expand_mapping(node: Mapping, ctx: Context, kind: str | None) -> dict:
    out: dict = {}
    previous: bool | None = None
    for key, value in node.items():
        match = DIRECTIVE.match(key) if isinstance(key, str) else None
        if match:
            word, rest = match.group(1), match.group(2).strip()
            if word == "each":
                name, _, source = rest.partition(" in ")
                values = evaluate(source, ctx.scope)
                pairs = values.items() if isinstance(values, Mapping) else (values or [])
                for v in pairs:
                    bound = {"key": v[0], "value": v[1]} if isinstance(values, Mapping) else v
                    out.update(expand_mapping(value or {}, ctx.child(**{name.strip(): bound}), kind))
                previous = None
                continue
            take = branch(word, rest, ctx, previous)
            if take:
                out.update(expand_mapping(value or {}, ctx, kind))
            previous = previous_after(word, take, previous)
            continue
        previous = None
        new_key = to_text(substitute(key, ctx.scope)) if isinstance(key, str) and "${{" in key else key
        if new_key in out:
            raise ExpandError(f"{ctx.file}: duplicate key {new_key!r} after expansion")
        child_kind = new_key if new_key in KINDS else kind
        out[new_key] = expand(value, ctx, child_kind)
    return out


def expand(node: object, ctx: Context, kind: str | None = None) -> object:
    if isinstance(node, str):
        return substitute(node, ctx.scope) if "${{" in node else node
    if isinstance(node, list):
        return expand_sequence(node, ctx, kind)
    if isinstance(node, dict):
        return expand_mapping(node, ctx, kind)
    return node


def expand_pipeline(path: Path, repositories: dict[str, Path], parameters: Mapping[str, object]) -> dict:
    document = load(path)
    path = path.resolve()
    params = bind(document.get("parameters") or [], parameters, str(path))
    repos = {**repositories, "self": path.parents[1]}
    ctx = Context(path, path.parents[1], repos, {"parameters": params}, aliases=repository_aliases(document))
    body = {k: v for k, v in document.items() if k != "parameters"}
    return expand(body, ctx)  # type: ignore[return-value]


def parameter_combinations(path: Path) -> Iterator[dict[str, object]]:
    """Every combination of a pipeline's runtime parameters that have `values` or are booleans."""
    declared = load(path).get("parameters") or []
    choices = []
    for item in declared:
        if item.get("values"):
            choices.append([(item["name"], v) for v in item["values"]])
        elif item.get("type") == "boolean":
            choices.append([(item["name"], False), (item["name"], True)])
    for combo in itertools.product(*choices):
        yield dict(combo)


# ------------------------------------------------------------------------------------------------ graph checks
def as_list(value: object) -> list:
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def stage_problems(pipeline: Mapping) -> list[str]:
    problems: list[str] = []
    stages = pipeline.get("stages") or []
    names = [s.get("stage") for s in stages]
    for name in {n for n in names if names.count(n) > 1}:
        problems.append(f"stage {name} defined twice")
    known = set(names)
    aliases = {"self"} | {r.get("repository") for r in (pipeline.get("resources") or {}).get("repositories") or []}
    resources = pipeline_resources(pipeline)
    problems.extend(resource_problems(pipeline))
    for stage in stages:
        name = stage.get("stage")
        if stage.get("dependsOn") is None:
            problems.append(f"{name}: dependsOn is missing or empty; every stage must state it ([] for none)")
        deps = as_list(stage.get("dependsOn"))
        for dep in {d for d in deps if deps.count(d) > 1}:
            problems.append(f"{name}: dependsOn lists {dep} twice")
        for dep in deps:
            if dep not in known:
                problems.append(f"{name}: depends on unknown stage {dep}")
        for ref in re.findall(r"dependencies\.([A-Za-z0-9_]+)\.", str(stage.get("condition", ""))):
            if ref not in deps:
                problems.append(f"{name}: condition reads dependencies.{ref} but does not depend on it")
        for alias in TRIGGERING_ALIAS.findall(str(stage.get("condition", ""))):
            if alias not in resources:
                problems.append(f"{name}: condition compares Resources.TriggeringAlias with {alias}, not a pipeline resource")
        jobs = stage.get("jobs") or []
        job_names = [j.get("job") or j.get("deployment") for j in jobs]
        for jn in {n for n in job_names if job_names.count(n) > 1}:
            problems.append(f"{name}: job {jn} defined twice")
        for job in jobs:
            for ref in re.findall(r"stageDependencies\.([A-Za-z0-9_]+)\.", str(job.get("variables", ""))):
                if ref not in deps:
                    problems.append(f"{name}: job variables read stageDependencies.{ref} but the stage does not depend on it")
            for dep in as_list(job.get("dependsOn")):
                if dep not in job_names:
                    problems.append(f"{name}: job depends on unknown job {dep}")
            step_names = [s.get("name") for s in steps_of(job) if s.get("name")]
            for sn in {n for n in step_names if step_names.count(n) > 1}:
                # Azure DevOps refuses the whole run: "The step name ... appears more than once".
                problems.append(f"{name}: job {job.get('job') or job.get('deployment')}: step name {sn} appears more than once")
            for step in steps_of(job):
                if "checkout" in step and step["checkout"] not in aliases:
                    problems.append(f"{name}: checkout of undeclared repository {step['checkout']}")
                if "download" in step and step["download"] not in {"current", "none"} | set(resources):
                    problems.append(f"{name}: download from {step['download']}, not current, none or a pipeline resource")
            downloads = [s for s in steps_of(job) if "download" in s]
            if resources and "deployment" in job and not downloads:
                # Without a download step a deployment job fetches every artifact of every pipeline resource, from
                # another project too (Learn, "Deployment jobs": the download task is auto-injected in deploy).
                problems.append(f"{name}: deployment job {job['deployment']} has no download step (it gets all resource artifacts)")
    if "${{" in str(pipeline):
        problems.append("unexpanded template expression left in the pipeline")
    return problems


TRIGGERING_ALIAS = re.compile(r"variables\['Resources\.TriggeringAlias'\]\s*,\s*'([^']*)'", re.IGNORECASE)


def pipeline_resources(pipeline: Mapping) -> dict[str, Mapping]:
    """resources.pipelines by alias (the `pipeline` property)."""
    found: dict[str, Mapping] = {}
    for item in (pipeline.get("resources") or {}).get("pipelines") or []:
        if isinstance(item, Mapping) and item.get("pipeline"):
            found[str(item["pipeline"])] = item
    return found


def resource_problems(pipeline: Mapping) -> list[str]:
    problems: list[str] = []
    items = (pipeline.get("resources") or {}).get("pipelines") or []
    aliases = [str(i.get("pipeline")) for i in items if isinstance(i, Mapping)]
    for alias in {a for a in aliases if aliases.count(a) > 1}:
        problems.append(f"pipeline resource {alias} declared twice")
    for item in items:
        if not isinstance(item, Mapping) or not item.get("pipeline") or not item.get("source"):
            problems.append(f"pipeline resource {item!r} needs `pipeline` (alias) and `source`")
            continue
        trigger = item.get("trigger")
        if isinstance(trigger, Mapping) and "stages" in trigger and not isinstance(trigger["stages"], list):
            problems.append(f"pipeline resource {item['pipeline']}: trigger.stages must be a list of stage names")
    for item in (pipeline.get("resources") or {}).get("repositories") or []:
        name = str(item.get("name", "")) if isinstance(item, Mapping) else ""
        if isinstance(item, Mapping) and item.get("type") == "git" and name.count("/") > 1:
            problems.append(f"repository resource {item.get('repository')}: name {name} is not <project>/<repository>")
    return problems


def steps_of(job: Mapping) -> list[Mapping]:
    if "steps" in job:
        return job["steps"] or []
    deploy = ((job.get("strategy") or {}).get("runOnce") or {}).get("deploy") or {}
    return deploy.get("steps") or []


def service_connections(pipeline: Mapping) -> set[str]:
    found = set()
    for stage in pipeline.get("stages") or []:
        for job in stage.get("jobs") or []:
            for step in steps_of(job):
                inputs = step.get("inputs") or {}
                if "azureSubscription" in inputs:
                    found.add(str(inputs["azureSubscription"]))
    return found


def deployment_environments(pipeline: Mapping) -> set[str]:
    return {str(job["environment"]) for stage in pipeline.get("stages") or [] for job in stage.get("jobs") or [] if "deployment" in job}
