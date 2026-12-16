#!/usr/bin/env python3
"""T2, no public path to the private API (guide page 13): call each gateway from the internet side.

  t2_public_refused.py --suffix <sfx> [--environment dev --environment prod] [--require-up] [--key-env NAME]

Run it where an outsider would stand: a Microsoft-hosted agent or your laptop. Two cases, by the environment's
foundry_agents_enabled (environments/<env>/gateway.tfvars, ADR-050; --environments-dir to read another copy):
  - off: public network access is Disabled, so APIM answers 403 to anything; any other status means pass 2 has not
    closed it yet (check T9).
  - on: public access stays on for the Foundry entrance, so APIM's key check and the policies carry the boundary
    (ADR-053). Without a gateway key (the pipeline's run), a chat call to /openai and to /foundry/openai must both
    answer 401 subscription_key_missing: APIM checks the key before any policy, so the internet learns nothing more.
    With --key-env, the named environment variable holds an agent's gateway key (kind app: its product opens /openai
    only), which a person read for this run; then /openai must answer 403 private_access_only (the private API refuses
    every internet address before it reads a token) and /foundry/openai 401 subscription_key_invalid (the key opens
    no other entrance).
A gateway name that does not resolve means the environment is down (skipped, or failed with --require-up). The calls
carry no token and a one-word prompt; the key is sent as the api-key header and never printed. Prints a JSON report.
"""

from __future__ import annotations

import argparse
import json
import os
import socket
import ssl
import sys
import urllib.error
import urllib.request
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from urllib.parse import urlsplit

from pipeline_lib import ENVIRONMENTS, ENVIRONMENTS_DIR, LabNames, foundry_agents_enabled

API_VERSION = "2024-10-21"
DEPLOYMENT = "gpt-5-mini"
CHAT = "/deployments/{deployment}/chat/completions?api-version={version}"
BODY = json.dumps({"messages": [{"role": "user", "content": "ping"}]}).encode()


@dataclass(frozen=True, slots=True)
class Probe:
    resolved: bool
    status: int | None
    error: str | None
    code: str | None = None  # error.code of the uniform error body, when there is one


@dataclass(frozen=True, slots=True)
class Verdict:
    environment: str
    host: str
    result: str  # PASS, FAIL or SKIP
    detail: str


def _error_code(raw: bytes) -> str | None:
    try:
        return str(json.loads(raw.decode("utf-8"))["error"]["code"])
    except (ValueError, KeyError, TypeError, UnicodeDecodeError):
        return None


def probe(url: str, timeout: float, data: bytes | None = None, key: str | None = None) -> Probe:
    host = urlsplit(url).hostname or ""
    try:
        socket.getaddrinfo(host, 443)
    except socket.gaierror as exc:
        return Probe(resolved=False, status=None, error=str(exc))
    headers = {"Content-Type": "application/json"} if data is not None else {}
    if key:
        headers["api-key"] = key
    request = urllib.request.Request(url, data=data, headers=headers, method="POST" if data is not None else "GET")  # noqa: S310 - https URLs built here
    try:
        with urllib.request.urlopen(request, timeout=timeout, context=ssl.create_default_context()) as response:  # noqa: S310
            return Probe(resolved=True, status=response.status, error=None, code=_error_code(response.read(4096)))
    except urllib.error.HTTPError as exc:
        return Probe(resolved=True, status=exc.code, error=None, code=_error_code(exc.read(4096)))
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return Probe(resolved=True, status=None, error=str(getattr(exc, "reason", exc)))


def classify(environment: str, host: str, result: Probe, *, require_up: bool) -> Verdict:
    """A gateway without public access: 403 or no connection."""
    if not result.resolved:
        outcome = "FAIL" if require_up else "SKIP"
        return Verdict(environment, host, outcome, "the gateway name does not resolve: the environment is down")
    if result.status == 403:
        return Verdict(environment, host, "PASS", "403: public network access is disabled")
    if result.status is None:
        return Verdict(environment, host, "PASS", f"no connection from the internet ({result.error})")
    return Verdict(environment, host, "FAIL", f"HTTP {result.status}: the gateway answers publicly; pass 2 has not closed it (T9)")


# What each entrance must answer the internet, without and with an agent's gateway key (ADR-053).
EXPECTED = {
    False: {"/openai": (401, "subscription_key_missing"), "/foundry/openai": (401, "subscription_key_missing")},
    True: {"/openai": (403, "private_access_only"), "/foundry/openai": (401, "subscription_key_invalid")},
}


def classify_foundry(environment: str, host: str, private: Probe, foundry: Probe, *, require_up: bool, keyed: bool = False) -> Verdict:
    """A gateway with the Foundry entrance: nothing without a key; with an app's key, /openai still refuses the internet."""
    if not private.resolved:
        outcome = "FAIL" if require_up else "SKIP"
        return Verdict(environment, host, outcome, "the gateway name does not resolve: the environment is down")
    expected = EXPECTED[keyed]
    problems = []
    for path, answer in (("/openai", private), ("/foundry/openai", foundry)):
        status, code = expected[path]
        if (answer.status, answer.code) != (status, code):
            problems.append(f"{path} answered {answer.status} {answer.code or answer.error or ''}".strip() + f" instead of {status} {code}")
    if problems:
        hint = (
            " (403 on both: public access is off although foundry_agents_enabled is true, see T9)"
            if private.status == foundry.status == 403
            else ""
        )
        return Verdict(environment, host, "FAIL", "; ".join(problems) + hint)
    if keyed:
        detail = "with an app's key: /openai 403 private_access_only from the internet; /foundry/openai 401 subscription_key_invalid"
        return Verdict(environment, host, "PASS", detail)
    return Verdict(environment, host, "PASS", "without a key: /openai and /foundry/openai 401 subscription_key_missing")


def run(
    suffix: str,
    environments: Sequence[str],
    location: str,
    *,
    timeout: float,
    require_up: bool,
    prober: Callable[..., Probe] = probe,
    foundry_on: Callable[[str], bool] = foundry_agents_enabled,
    key: str | None = None,
) -> list[Verdict]:
    verdicts = []
    for env in environments:
        host = LabNames(environment=env, location=location, suffix=suffix).apim_host
        if not foundry_on(env):
            verdicts.append(classify(env, host, prober(f"https://{host}/", timeout), require_up=require_up))
            continue
        chat = CHAT.format(deployment=DEPLOYMENT, version=API_VERSION)
        extra = {"key": key} if key else {}
        private = prober(f"https://{host}/openai{chat}", timeout, BODY, **extra)
        foundry = prober(f"https://{host}/foundry/openai{chat}", timeout, BODY, **extra) if private.resolved else private
        verdicts.append(classify_foundry(env, host, private, foundry, require_up=require_up, keyed=bool(key)))
    return verdicts


def main(argv: Sequence[str] | None = None, prober: Callable[..., Probe] = probe) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--suffix", required=True, help="NAME_SUFFIX (bootstrap output name_suffix)")
    parser.add_argument("--environment", action="append", choices=list(ENVIRONMENTS), help="default: dev and prod")
    parser.add_argument("--location", default="eastus2")
    parser.add_argument("--timeout", type=float, default=15)
    parser.add_argument("--require-up", action="store_true", help="fail instead of skipping an environment that is down")
    parser.add_argument("--environments-dir", type=Path, default=ENVIRONMENTS_DIR, help="where <env>/gateway.tfvars is")
    parser.add_argument(
        "--key-env", metavar="NAME", help="environment variable holding an app's gateway key (never printed): proves /openai's source check"
    )
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    key = None
    if args.key_env:
        key = os.environ.get(args.key_env, "").strip()
        if not key:
            print(f"T2: --key-env {args.key_env}: the variable is not set or empty", file=sys.stderr)
            return 2
    verdicts = run(
        args.suffix,
        args.environment or list(ENVIRONMENTS),
        args.location,
        timeout=args.timeout,
        require_up=args.require_up,
        prober=prober,
        foundry_on=lambda env: foundry_agents_enabled(env, args.environments_dir),
        key=key,
    )
    print(json.dumps({"test": "T2", "results": [asdict(v) for v in verdicts]}, indent=2))
    return 1 if any(v.result == "FAIL" for v in verdicts) else 0


if __name__ == "__main__":
    sys.exit(main())
