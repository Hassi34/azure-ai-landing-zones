"""Refuse a push that would publish something personal or secret.   Usage: python3 -I -B tools/check_public.py

Checks every file git would add or has tracked (git ls-files --cached --others --exclude-standard), so run it inside
the repository. setup.sh installs it as the pre-push hook.

1. Your own values, case-insensitive: those in ~/.aiplz-lab.env (written by ai-gateway-lab/lab.py values: tenant,
   subscription, mailbox, Azure DevOps organisation, test-user domain, name suffix) and, if there is one, the
   "never_public" list of _private/values.json. Both files stay off the repository; without either, only checks 2-4 run.
2. Email addresses outside the placeholder and documentation domains below.
3. Files that only belong on this machine (state, plans, auto.tfvars, backend settings, overrides, keys, .env), and
   file names that carry a computer or person's name (a sync tool's conflict copy, e.g. "x-Jane's MacBook Pro.hcl").
   Your own values (check 1) are looked for in file names too.
4. Secret-looking text: storage keys, SAS signatures, private keys, GitHub and Slack tokens.
Exit code 1 when anything is found. Standard library only.
"""

from __future__ import annotations

import fnmatch
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

ROOT = Path(subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=True).stdout.strip())

ALLOWED_EMAIL_DOMAINS = {
    "contoso.com", "fabrikam.com", "fabrikam.onmicrosoft.com", "example.com", "example.org", "example.net",
    "example.test", "microsoft.com", "yourcompany.com", "users.noreply.github.com",
}
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,})")
LOCAL_ONLY = ["*.tfstate", "*.tfstate.*", "*.tfplan", "tfplan", "*.auto.tfvars", "*.backend.hcl", "backend.hcl",
              "*_override.tf", ".env", ".env.*", "*.pem", "*.pfx", "*.key", "settings.local.json"]
CONFLICT_COPY = re.compile(
    r"MacBook|iMac|Mac mini|Mac Studio|DESKTOP-|LAPTOP-|['\u2019]s |\(conflicted copy|\(\d+\)\.", re.I)
SECRETS = {
    "storage account key": re.compile(r"AccountKey=[A-Za-z0-9+/=]{20,}"),
    "SAS signature": re.compile(r"[?&]sig=[A-Za-z0-9%+/=]{20,}"),
    "private key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "GitHub token": re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}"),
    "Slack token": re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}"),
}


def files() -> list[Path]:
    out = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                         capture_output=True, check=True, cwd=ROOT).stdout
    return [ROOT / p for p in out.decode().split("\0") if p]


ENV_FILE = Path(os.environ.get("LAB_ENV_FILE", Path.home() / ".aiplz-lab.env"))
EXAMPLES = {"11111111-1111-4111-8111-111111111111", "22222222-2222-4222-8222-222222222222", "john.doe@contoso.com",
            "contoso-healthcare", "contoso.com", "a23d5"}   # the repository's own example values (lab.py PLACEHOLDER)


def env_values() -> list[str]:
    """The developer's values from ~/.aiplz-lab.env, in the forms they take in files."""
    if not ENV_FILE.is_file():
        return []
    env: dict[str, str] = {}
    for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        parts = shlex.split(line, comments=True)
        if len(parts) == 2 and parts[0] == "export" and "=" in parts[1]:
            key, value = parts[1].split("=", 1)
            env[key] = value.lower()
    found = [env[k] for k in ("TENANT_ID", "SUB_ID", "ADMIN_EMAIL") if env.get(k)]
    if env.get("ADO_ORG"):   # an organisation name can be a common word: only in the forms the code uses
        found += [f"dev.azure.com/{env['ADO_ORG']}", f"({env['ADO_ORG']})"]
    if env.get("TENANT_DOMAIN") and env["TENANT_DOMAIN"] not in ALLOWED_EMAIL_DOMAINS:
        found.append(env["TENANT_DOMAIN"])
    if env.get("SFX"):       # 5 characters: only in resource names, never in a hash that happens to contain them
        found += [f"tf{env['SFX']}", f"-eus2-{env['SFX']}"]
    return [v for v in found if v not in EXAMPLES]


def never_public() -> list[str]:
    real = env_values()
    path = ROOT / "_private" / "values.json"
    if path.is_file():
        real += [v.lower() for v in json.loads(path.read_text(encoding="utf-8"))["never_public"]]
    if not real:
        print("note: no ~/.aiplz-lab.env or _private/values.json, so no values of yours are checked "
              "(only checks 2-4 run)")
    return sorted(set(real))


def main() -> int:
    real = never_public()
    problems: list[str] = []
    checked = 0
    for path in files():
        rel = path.relative_to(ROOT).as_posix()
        if any(fnmatch.fnmatch(path.name, pattern) for pattern in LOCAL_ONLY):
            problems.append(f"{rel}: a local-only file (ignore it in .gitignore)")
            continue
        if CONFLICT_COPY.search(path.name):
            problems.append(f"{rel}: the file name looks like a conflict copy with a computer or person's name")
        problems += [f"{rel}: a private value in the file name ({value[:4]}…)"
                     for value in real if value in rel.lower()]
        try:
            raw = path.read_bytes()
        except OSError:
            continue
        if b"\0" in raw[:8192]:
            continue
        text = raw.decode("utf-8", errors="replace")
        lower = text.lower()
        checked += 1
        problems += [f"{rel}: a private value ({value[:4]}…)" for value in real if value in lower]
        problems += [f"{rel}: email at {m.group(1)}" for m in EMAIL.finditer(text)
                     if m.group(1).lower() not in ALLOWED_EMAIL_DOMAINS]
        problems += [f"{rel}: {name}" for name, pattern in SECRETS.items() if pattern.search(text)]
    for line in sorted(set(problems)):
        print("PRIVATE?", line)
    print(f"{checked} files checked, {len(set(problems))} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
