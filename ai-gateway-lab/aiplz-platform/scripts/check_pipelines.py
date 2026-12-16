#!/usr/bin/env python3
"""Check the Azure DevOps YAML of the three repositories offline.

  check_pipelines.py                                   the three sibling repositories of this one, if present
  check_pipelines.py --repository <path> [...] [--allow-missing-repositories]

For every pipelines/**/*.yml it checks that the file parses, and for every `template:` reference that:
  - the file exists (relative to the referencing file, or <alias> repository root for path@alias),
  - the template's kind (steps, jobs, stages, variables) matches where it is inserted,
  - every passed parameter is declared, every parameter without a default is passed,
  - literal values respect the declared `values` and type (boolean, number, object),
and that every `parameters.<name>` a file uses is declared in it. Template expressions (`${{ }}`) and macros
(`$( )`) are values the checker cannot evaluate: they are accepted as they are. An alias resolves through the file's
own `resources.repositories` when it declares one (`name: <project>/<repository>`, also across projects, ADR-047),
otherwise through the lab's three aliases. Needs PyYAML.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field
from pathlib import Path

import yaml

ALIASES = {
    "platform": "aiplz-platform",
    "gwcfg": "aiplz-gateway-config",
    "agent": "agent-staff-assistant",
}
KINDS = ("steps", "jobs", "stages", "variables")
USAGE = re.compile(r"parameters\.([A-Za-z_][A-Za-z0-9_]*)|parameters\[\s*'([^']+)'\s*\]")


@dataclass(frozen=True, slots=True)
class Parameter:
    name: str
    type: str
    has_default: bool
    values: tuple[str, ...] | None


@dataclass(slots=True)
class Report:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    files: int = 0
    references: int = 0


@dataclass(frozen=True, slots=True)
class Reference:
    path: str
    passed: dict
    kind: str | None


def is_expression(value: object) -> bool:
    return isinstance(value, str) and ("${{" in value or "$(" in value or "$[" in value)


class UniqueKeyLoader(yaml.SafeLoader):
    """Azure DevOps refuses a mapping that repeats a key, conditional keys such as `${{ else }}` included; PyYAML
    would silently keep the last one."""

    def construct_mapping(self, node: yaml.MappingNode, deep: bool = False) -> dict:
        seen: set[object] = set()
        for key_node, _ in node.value:
            key = self.construct_object(key_node, deep=deep)  # type: ignore[no-untyped-call]
            if key in seen:
                raise yaml.constructor.ConstructorError(None, None, f"duplicate key {key!r}", key_node.start_mark)
            seen.add(key)
        return super().construct_mapping(node, deep=deep)


def load(path: Path) -> object:
    with path.open(encoding="utf-8") as handle:
        return yaml.load(handle, Loader=UniqueKeyLoader)  # noqa: S506 (a SafeLoader subclass)


def declared_parameters(document: object) -> dict[str, Parameter]:
    params: dict[str, Parameter] = {}
    if not isinstance(document, dict):
        return params
    for item in document.get("parameters") or []:
        if isinstance(item, dict) and "name" in item:
            values = item.get("values")
            params[str(item["name"])] = Parameter(
                name=str(item["name"]),
                type=str(item.get("type", "string")),
                has_default="default" in item,
                values=tuple(str(v) for v in values) if isinstance(values, list) else None,
            )
    return params


def template_kind(document: object) -> str | None:
    if isinstance(document, dict):
        for kind in KINDS:
            if kind in document:
                return kind
    return None


def references(node: object, kind: str | None = None) -> Iterator[Reference]:
    """Every `template:` reference with the kind of list it sits in. Passed parameters are not searched."""
    if isinstance(node, dict):
        if isinstance(node.get("template"), str):
            yield Reference(node["template"], node.get("parameters") or {}, kind)
            return
        for key, value in node.items():
            if key == "parameters":
                continue
            child_kind = key if key in KINDS else kind
            yield from references(value, child_kind)
    elif isinstance(node, list):
        for item in node:
            yield from references(item, kind)


def passed_keys(passed: object) -> set[str]:
    """Parameter names passed, including those inside conditional insertions (${{ if }}: {...})."""
    keys: set[str] = set()
    if isinstance(passed, dict):
        for key, value in passed.items():
            if isinstance(key, str) and key.startswith("${{"):
                keys |= passed_keys(value)
            else:
                keys.add(str(key))
    return keys


def literal_values(passed: object) -> Iterator[tuple[str, object]]:
    if isinstance(passed, dict):
        for key, value in passed.items():
            if isinstance(key, str) and key.startswith("${{"):
                yield from literal_values(value)
            else:
                yield str(key), value


def check_value(param: Parameter, value: object) -> str | None:
    if is_expression(value):
        return None
    if param.type == "boolean":
        if not isinstance(value, bool) and str(value).lower() not in ("true", "false"):
            return f"expects a boolean, got {value!r}"
    elif param.type == "number":
        if isinstance(value, bool) or not isinstance(value, int | float):
            try:
                float(str(value))
            except ValueError:
                return f"expects a number, got {value!r}"
    elif param.type in ("object", "stepList", "jobList", "stageList", "step", "job", "stage") and (
        value is not None and not isinstance(value, list | dict)
    ):
        return f"expects {param.type}, got the scalar {value!r}"
    if param.values is not None and not isinstance(value, list | dict):
        text = str(value).lower() if isinstance(value, bool) else str(value)
        if text not in param.values:
            return f"{value!r} is not one of {list(param.values)}"
    return None


def file_aliases(document: object) -> dict[str, str]:
    """Alias -> repository name: the lab's three, overridden by the file's resources.repositories (project/repository)."""
    aliases = dict(ALIASES)
    resources = document.get("resources") if isinstance(document, dict) else None
    declared = resources.get("repositories") if isinstance(resources, dict) else None
    for item in declared or []:
        if isinstance(item, dict) and item.get("repository") and item.get("name"):
            aliases[str(item["repository"])] = str(item["name"]).rsplit("/", 1)[-1]
    return aliases


def resolve(
    reference: str, source: Path, own_repo: Path, repos: dict[str, Path], aliases: dict[str, str] | None = None
) -> tuple[Path | None, str | None]:
    """Return (path, problem). A missing repository yields (None, None) when allowed by the caller."""
    aliases = ALIASES if aliases is None else aliases
    if "@" in reference:
        relative, alias = reference.rsplit("@", 1)
        if alias == "self":
            root = own_repo
        elif alias in aliases:
            name = aliases[alias]
            root = repos.get(name)
            if root is None:
                return None, f"repository {name} (@{alias}) is not available"
        else:
            return None, f"unknown repository alias @{alias}"
        return root / relative, None
    return source.parent / reference, None


def usage_problems(path: Path, text: str, declared: dict[str, Parameter]) -> list[str]:
    problems = []
    for match in USAGE.finditer(text):
        name = match.group(1) or match.group(2)
        if name not in declared:
            line = text.count("\n", 0, match.start()) + 1
            problems.append(f"{path}:{line}: parameters.{name} is used but not declared")
    return problems


def check_repositories(repos: dict[str, Path], *, allow_missing: bool) -> Report:
    report = Report()
    documents: dict[Path, object] = {}
    broken: set[Path] = set()
    for root in repos.values():
        for path in sorted((root / "pipelines").rglob("*.yml")):
            report.files += 1
            try:
                documents[path.resolve()] = load(path)
            except yaml.YAMLError as exc:
                broken.add(path.resolve())
                report.errors.append(f"{path}: does not parse: {exc}")
    for root in repos.values():
        for path in sorted((root / "pipelines").rglob("*.yml")):
            document = documents.get(path.resolve())
            if document is None:
                continue
            report.errors.extend(usage_problems(path, path.read_text(encoding="utf-8"), declared_parameters(document)))
            aliases = file_aliases(document)
            for ref in references(document):
                report.references += 1
                if is_expression(ref.path):
                    report.warnings.append(f"{path}: template path {ref.path!r} is an expression, not checked")
                    continue
                target, problem = resolve(ref.path, path, root, repos, aliases)
                if target is None:
                    (report.warnings if allow_missing and problem and "not available" in problem else report.errors).append(
                        f"{path}: {ref.path}: {problem}"
                    )
                    continue
                target = target.resolve()
                if target in broken:
                    continue
                if target not in documents:
                    if not target.is_file():
                        report.errors.append(f"{path}: template {ref.path} does not exist ({target})")
                        continue
                    documents[target] = load(target)
                template = documents[target]
                kind = template_kind(template)
                if ref.kind and kind and ref.kind != kind:
                    report.errors.append(f"{path}: {ref.path} is a {kind} template inserted into {ref.kind}")
                declared = declared_parameters(template)
                given = passed_keys(ref.passed)
                for name in sorted(given - declared.keys()):
                    report.errors.append(f"{path}: {ref.path}: parameter {name!r} is not declared by the template")
                for name, param in sorted(declared.items()):
                    if not param.has_default and name not in given:
                        report.errors.append(f"{path}: {ref.path}: required parameter {name!r} is not passed")
                for name, value in literal_values(ref.passed):
                    if name in declared:
                        problem = check_value(declared[name], value)
                        if problem:
                            report.errors.append(f"{path}: {ref.path}: parameter {name!r} {problem}")
    return report


def default_repositories(here: Path) -> dict[str, Path]:
    lab = here.resolve().parent.parent
    return {name: lab / name for name in ALIASES.values() if (lab / name / "pipelines").is_dir()}


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repository", action="append", type=Path, help="a repository folder (repeatable)")
    parser.add_argument("--allow-missing-repositories", action="store_true", help="warn about @alias references to absent repositories")
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    repos = {p.resolve().name: p.resolve() for p in args.repository} if args.repository else default_repositories(Path(__file__).parent)
    if not repos:
        print("check_pipelines: no repository with a pipelines/ folder found", file=sys.stderr)
        return 1
    report = check_repositories(repos, allow_missing=args.allow_missing_repositories)
    for warning in report.warnings:
        print(f"warning: {warning}")
    for problem in report.errors:
        print(f"error: {problem}")
    print(
        f"check_pipelines: {report.files} files, {report.references} template references, "
        f"{len(report.errors)} errors, {len(report.warnings)} warnings ({', '.join(sorted(repos))})"
    )
    return 1 if report.errors else 0


if __name__ == "__main__":
    sys.exit(main())
