"""Fakes shared by the script tests: no az, terraform, git or docker ever runs."""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path

import pytest

from pipeline_lib import CommandError, Result

Handler = Callable[[list[str], Mapping[str, str]], Result | str | dict | list | int]


class FakeRunner:
    """Records every command; `handler(args, env)` answers it (Result, stdout text, JSON-able value or exit code)."""

    def __init__(self, handler: Handler | None = None) -> None:
        self.handler = handler or (lambda args, env: "")
        self.calls: list[tuple[list[str], dict[str, str]]] = []

    def run(self, args: Sequence[str], *, env=None, cwd=None, check=True, stream=False) -> Result:
        args = list(args)
        env = dict(env or {})
        self.calls.append((args, env))
        answer = self.handler(args, env)
        if isinstance(answer, Result):
            result = answer
        elif isinstance(answer, int) and not isinstance(answer, bool):
            result = Result(answer, "", "")
        elif isinstance(answer, str):
            result = Result(0, answer, "")
        else:
            result = Result(0, json.dumps(answer), "")
        if check and result.code != 0:
            raise CommandError(args, result.code, result.stderr)
        return result

    def json(self, args: Sequence[str], **kwargs) -> object:
        result = self.run(args, **kwargs)
        return json.loads(result.stdout) if result.stdout.strip() else None

    def commands(self, program: str) -> list[list[str]]:
        return [args for args, _ in self.calls if args and args[0] == program]


@pytest.fixture
def lab_root() -> Path:
    """The folder that holds the three repositories."""
    return Path(__file__).resolve().parents[3]


@pytest.fixture(autouse=True)
def _no_pipeline(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("TF_BUILD", raising=False)
