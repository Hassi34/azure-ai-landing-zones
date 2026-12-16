"""Runs the checks in order and prints one JSON report to stdout. Exit codes: 0 all passed, 1 a check failed,
2 the job's configuration is invalid (nothing was called)."""

from __future__ import annotations

import json
import os
import sys
import time
import uuid
from collections.abc import Callable, Mapping
from datetime import UTC, datetime
from typing import TextIO

import httpx

from smoke.adapters import ManagedIdentityTokenSource, Resolver, SocketResolver, TokenSource
from smoke.checks import CHECKS, CheckResult, Context
from smoke.config import ConfigError, SmokeConfig, load_config

EXIT_PASSED = 0
EXIT_FAILED = 1
EXIT_CONFIG = 2
SUITE = "staff-assistant-smoke"


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def run_checks(ctx: Context, clock: Callable[[], float] = time.perf_counter) -> list[CheckResult]:
    results: list[CheckResult] = []
    for check_id, check in CHECKS:
        if check_id == "APP" and not ctx.config.app_url:
            continue
        if ctx.config.selected is not None and check_id not in ctx.config.selected:
            continue
        started = clock()
        try:
            result = check(ctx)
        except Exception as error:  # one broken check must not hide the others
            result = CheckResult(check_id, check_id, False, f"check raised {type(error).__name__}: {error}")
        result.duration_ms = round((clock() - started) * 1000)
        results.append(result)
    return results


def build_report(config: SmokeConfig | None, marker: str, started: str, results: list[CheckResult]) -> dict:
    return {
        "suite": SUITE,
        "environment": config.environment if config else None,
        "gateway": config.gateway_host if config else None,
        "marker": marker,
        "started_at": started,
        "finished_at": _now(),
        "passed": bool(results) and all(result.passed for result in results),
        "results": [
            {
                "id": result.id,
                "name": result.name,
                "passed": result.passed,
                "detail": result.detail,
                "duration_ms": result.duration_ms,
                "evidence": result.evidence,
            }
            for result in results
        ],
    }


def main(
    env: Mapping[str, str] | None = None,
    *,
    http: httpx.Client | None = None,
    tokens: TokenSource | None = None,
    resolver: Resolver | None = None,
    out: TextIO | None = None,
    err: TextIO | None = None,
) -> int:
    out = out or sys.stdout
    err = err or sys.stderr
    started = _now()
    marker = f"SMOKE-{uuid.uuid4().hex[:12]}"
    try:
        config = load_config(os.environ if env is None else env)
    except ConfigError as error:
        report = build_report(None, marker, started, [])
        report["error"] = str(error)
        print(json.dumps(report, indent=2), file=out)
        print(f"CONFIG ERROR {error}", file=err)
        return EXIT_CONFIG

    client = http or httpx.Client(timeout=config.timeout_seconds, follow_redirects=False)
    try:
        ctx = Context(
            config=config,
            http=client,
            tokens=tokens or ManagedIdentityTokenSource(),
            resolver=resolver or SocketResolver(),
            marker=marker,
        )
        results = run_checks(ctx)
    finally:
        if http is None:
            client.close()

    for result in results:  # one human-readable line per check for the job log
        print(f"{'PASS' if result.passed else 'FAIL'} {result.id:<4} {result.name}: {result.detail}", file=err)
    report = build_report(config, marker, started, results)
    print(json.dumps(report, indent=2), file=out)
    return EXIT_PASSED if report["passed"] else EXIT_FAILED
