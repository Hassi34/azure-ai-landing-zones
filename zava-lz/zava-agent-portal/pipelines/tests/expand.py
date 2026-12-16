"""Offline expansion of Azure Pipelines YAML templates, for tests (portal ADR-0116).

Covers the template syntax these pipelines use: `${{ parameters.x }}` and `variables['Build.SourceBranch']`
references, `${{ if }}` / `${{ elseif }}` / `${{ else }}` and `${{ each }}` in mappings and sequences,
template references (local paths and `<path>@zava-platform`), parameter declarations (unknown names,
missing required values, `values:` lists) and the functions and(), or(), not(), eq(), ne(), startsWith(),
endsWith(), contains(), length(), join(), replace(), upper(), lower(), format(). Runtime macros `$(...)`
and runtime conditions are left as text. It is not Azure DevOps: it checks structure and references.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import yaml

EXPR = re.compile(r"\$\{\{(.*?)\}\}", re.S)
WHOLE = re.compile(r"^\s*\$\{\{(.*)\}\}\s*$", re.S)


class TemplateError(Exception):
    pass


# --- expressions --------------------------------------------------------------------------------------


class _Parser:
    TOKEN = re.compile(r"\s*(?:(?P<str>'(?:[^']|'')*')|(?P<num>-?\d+(?:\.\d+)?)|(?P<name>[A-Za-z_][\w.-]*)|(?P<op>[()\[\],]))")

    def __init__(self, text: str, scope: dict[str, Any]) -> None:
        self.tokens: list[tuple[str, str]] = []
        pos = 0
        text = text.strip()
        while pos < len(text):
            match = self.TOKEN.match(text, pos)
            if not match or match.end() == pos:
                raise TemplateError(f"cannot parse expression: {text!r}")
            kind = match.lastgroup or ""
            self.tokens.append((kind, match.group(kind)))
            pos = match.end()
        self.i = 0
        self.scope = scope

    def peek(self) -> tuple[str, str] | None:
        return self.tokens[self.i] if self.i < len(self.tokens) else None

    def take(self, value: str | None = None) -> tuple[str, str]:
        token = self.peek()
        if token is None or (value is not None and token[1] != value):
            raise TemplateError(f"expected {value!r}, got {token!r}")
        self.i += 1
        return token

    def parse(self) -> Any:
        value = self.expr()
        if self.peek() is not None:
            raise TemplateError(f"trailing tokens in expression: {self.tokens[self.i:]}")
        return value

    def expr(self) -> Any:
        kind, text = self.take()
        if kind == "str":
            return text[1:-1].replace("''", "'")
        if kind == "num":
            return float(text) if "." in text else int(text)
        if kind != "name":
            raise TemplateError(f"unexpected token {text!r}")
        if text in ("true", "True"):
            return True
        if text in ("false", "False"):
            return False
        nxt = self.peek()
        if nxt and nxt[1] == "(":
            self.take("(")
            args: list[Any] = []
            if self.peek() and self.peek()[1] != ")":  # type: ignore[index]
                args.append(self.expr())
                while self.peek() and self.peek()[1] == ",":  # type: ignore[index]
                    self.take(",")
                    args.append(self.expr())
            self.take(")")
            return call(text, args)
        value = self.lookup(text)
        while self.peek() and self.peek()[1] == "[":  # type: ignore[index]
            self.take("[")
            key = self.expr()
            self.take("]")
            value = index(value, key)
        return value

    def lookup(self, dotted: str) -> Any:
        head, *rest = dotted.split(".")
        if head not in self.scope:
            raise TemplateError(f"unknown name {head!r} in expression")
        value = self.scope[head]
        for part in rest:
            value = index(value, part)
        return value


def index(value: Any, key: Any) -> Any:
    if isinstance(value, dict):
        if key not in value:
            raise TemplateError(f"unknown key {key!r}")
        return value[key]
    if isinstance(value, list) and isinstance(key, int):
        return value[key]
    raise TemplateError(f"cannot index {type(value).__name__} with {key!r}")


def text(value: Any) -> str:
    if isinstance(value, bool):
        return "True" if value else "False"
    return "" if value is None else str(value)


def call(name: str, args: list[Any]) -> Any:
    n = name.lower()
    if n == "eq":
        return text(args[0]).lower() == text(args[1]).lower()
    if n == "ne":
        return text(args[0]).lower() != text(args[1]).lower()
    if n == "and":
        return all(truthy(a) for a in args)
    if n == "or":
        return any(truthy(a) for a in args)
    if n == "not":
        return not truthy(args[0])
    if n == "startswith":
        return text(args[0]).lower().startswith(text(args[1]).lower())
    if n == "endswith":
        return text(args[0]).lower().endswith(text(args[1]).lower())
    if n == "contains":
        return text(args[1]).lower() in text(args[0]).lower()
    if n == "length":
        return len(args[0])
    if n == "join":
        return text(args[0]).join(text(a) for a in args[1])
    if n == "replace":
        return text(args[0]).replace(text(args[1]), text(args[2]))
    if n == "upper":
        return text(args[0]).upper()
    if n == "lower":
        return text(args[0]).lower()
    if n == "format":
        return re.sub(r"\{(\d+)\}", lambda m: text(args[int(m.group(1)) + 1]), text(args[0]))
    raise TemplateError(f"unsupported function {name}()")


def truthy(value: Any) -> bool:
    if isinstance(value, str):
        return value.lower() not in ("", "false")
    return bool(value)


def evaluate(expression: str, scope: dict[str, Any]) -> Any:
    return _Parser(expression, scope).parse()


# --- templates ----------------------------------------------------------------------------------------


class Expander:
    def __init__(self, repo_root: Path, repositories: dict[str, Path], variables: dict[str, str]) -> None:
        self.repo_root = repo_root
        self.repositories = repositories  # repository alias -> checkout root
        self.variables = variables
        self.loaded: list[Path] = []

    def resolve(self, reference: str, current: Path) -> Path:
        if "@" in reference:
            path, alias = reference.rsplit("@", 1)
            if alias == "self":
                return (self.repo_root / path).resolve()
            if alias not in self.repositories:
                raise TemplateError(f"unknown repository resource {alias!r} in {reference}")
            return (self.repositories[alias] / path).resolve()
        return (current.parent / reference).resolve()

    def load(self, path: Path) -> dict[str, Any]:
        if not path.is_file():
            raise TemplateError(f"template not found: {path}")
        self.loaded.append(path)
        with path.open() as f:
            return yaml.safe_load(f) or {}

    def bind(self, declared: list[dict[str, Any]], passed: dict[str, Any], where: Path) -> dict[str, Any]:
        names = {p["name"] for p in declared}
        unknown = set(passed) - names
        if unknown:
            raise TemplateError(f"{where}: unknown parameters {sorted(unknown)}")
        values: dict[str, Any] = {}
        for p in declared:
            if p["name"] in passed:
                value = passed[p["name"]]
            elif "default" in p:
                value = p["default"]
            else:
                raise TemplateError(f"{where}: missing required parameter {p['name']!r}")
            if "values" in p and value not in p["values"]:
                raise TemplateError(f"{where}: {p['name']}={value!r} not in {p['values']}")
            if p.get("type") == "boolean" and isinstance(value, str):
                value = value.lower() == "true"
            values[p["name"]] = value
        return values

    def scope(self, parameters: dict[str, Any]) -> dict[str, Any]:
        return {"parameters": parameters, "variables": self.variables}

    def node(self, value: Any, scope: dict[str, Any], current: Path) -> Any:
        if isinstance(value, str):
            whole = WHOLE.match(value)
            if whole and "${{" not in whole.group(1):
                return evaluate(whole.group(1), scope)
            return EXPR.sub(lambda m: text(evaluate(m.group(1), scope)), value)
        if isinstance(value, list):
            return self.sequence(value, scope, current)
        if isinstance(value, dict):
            return self.mapping(value, scope, current)
        return value

    def directive(self, key: str) -> tuple[str, str] | None:
        match = WHOLE.match(key)
        if not match:
            return None
        inner = match.group(1).strip()
        for word in ("if", "elseif", "else", "each"):
            if inner == word or inner.startswith(word + " "):
                return word, inner[len(word) :].strip()
        return None

    def conditional(self, items: list[tuple[str, Any]], scope: dict[str, Any]) -> list[Any]:
        """Bodies chosen from a run of if / elseif / else entries (in order)."""
        chosen: list[Any] = []
        done = False
        for (word, expression), body in items:
            if word == "if":
                done = False
            if done:
                continue
            if word == "else" or truthy(evaluate(expression, scope)):
                chosen.append(body)
                done = True
        return chosen

    def mapping(self, value: dict[str, Any], scope: dict[str, Any], current: Path) -> dict[str, Any]:
        out: dict[str, Any] = {}
        chain: list[tuple[tuple[str, str], Any]] = []

        def flush() -> None:
            for body in self.conditional(chain, scope):
                out.update(self.node(body, scope, current))
            chain.clear()

        for key, body in value.items():
            d = self.directive(str(key))
            if d and d[0] in ("elseif", "else"):
                chain.append((d, body))
                continue
            flush()
            if d and d[0] == "if":
                chain.append((d, body))
            elif d and d[0] == "each":
                var, _, expression = d[1].partition(" in ")
                collection = evaluate(expression, scope)
                items = collection.items() if isinstance(collection, dict) else enumerate(collection)
                for k, v in items:
                    item = {"key": k, "value": v} if isinstance(collection, dict) else v
                    out.update(self.node(body, {**scope, var.strip(): item}, current))
            else:
                out[self.node(str(key), scope, current)] = self.node(body, scope, current)
        flush()
        return out

    def sequence(self, value: list[Any], scope: dict[str, Any], current: Path) -> list[Any]:
        out: list[Any] = []
        chain: list[tuple[tuple[str, str], Any]] = []

        def flush() -> None:
            for body in self.conditional(chain, scope):
                out.extend(self.node(body, scope, current))
            chain.clear()

        for item in value:
            d = self.directive(next(iter(item))) if isinstance(item, dict) and len(item) == 1 else None
            if d and d[0] in ("elseif", "else"):
                chain.append((d, next(iter(item.values()))))
                continue
            flush()
            if d and d[0] == "if":
                chain.append((d, next(iter(item.values()))))
            elif d and d[0] == "each":
                var, _, expression = d[1].partition(" in ")
                for element in evaluate(expression, scope):
                    out.extend(self.node(next(iter(item.values())), {**scope, var.strip(): element}, current))
            elif isinstance(item, dict) and "template" in item and not any(k in item for k in ("stage", "job", "deployment", "bash", "task")):
                out.extend(self.include(item, scope, current))
            else:
                out.append(self.node(item, scope, current))
        flush()
        return out

    def include(self, item: dict[str, Any], scope: dict[str, Any], current: Path) -> list[Any]:
        path = self.resolve(self.node(item["template"], scope, current), current)
        document = self.load(path)
        passed = self.node(item.get("parameters", {}), scope, current) or {}
        parameters = self.bind(document.get("parameters", []), passed, path)
        for section in ("stages", "jobs", "steps"):
            if section in document:
                return self.node(document[section], self.scope(parameters), path)
        raise TemplateError(f"{path}: no stages, jobs or steps")

    def pipeline(self, path: Path, runtime_parameters: dict[str, Any] | None = None) -> dict[str, Any]:
        document = self.load(path)
        parameters = self.bind(document.get("parameters", []), runtime_parameters or {}, path)
        expanded = dict(document)
        expanded["stages"] = self.node(document.get("stages", []), self.scope(parameters), path)
        return expanded


def walk(value: Any):
    """Every mapping inside an expanded document."""
    if isinstance(value, dict):
        yield value
        for v in value.values():
            yield from walk(v)
    elif isinstance(value, list):
        for v in value:
            yield from walk(v)
