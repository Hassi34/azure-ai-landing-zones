#!/usr/bin/env python3
"""Your values for the AI gateway lab, and your own working copies of its three repositories.

    python3 ai-gateway-lab/lab.py values    asks for your tenant, subscription, Azure DevOps organisation, … and
                                            writes them to ~/.aiplz-lab.env (guide 1.2). Then, in every new
                                            terminal:  source ~/.aiplz-lab.env
    python3 ai-gateway-lab/lab.py copy      copies aiplz-platform, aiplz-gateway-config and agent-staff-assistant
                                            into $LAB with your values written in, each a new git repository on
                                            main, ready for guide 2.2-2.4
    python3 ai-gateway-lab/lab.py publish   copies the changes you made in $LAB back into this repository with the
                                            placeholders put back, so this repository never holds your values

This repository is public, so its copies of the three repositories hold placeholders (tenant 1111…, subscription
2222…, organisation contoso-healthcare, mailbox john.doe@contoso.com). Your copies in $LAB hold your values; that is
where you build, commit and push to your Azure DevOps organisation. Standard library only.
"""

from __future__ import annotations

import fnmatch
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent              # <this repository>/ai-gateway-lab
REPOS = ("aiplz-platform", "aiplz-gateway-config", "agent-staff-assistant")
ENV_FILE = Path.home() / ".aiplz-lab.env"

# The placeholders this repository holds, by the variable that replaces them in your copy.
PLACEHOLDER = {
    "TENANT_ID": "11111111-1111-4111-8111-111111111111",
    "SUB_ID": "22222222-2222-4222-8222-222222222222",
    "ADO_ORG": "contoso-healthcare",
    "ADMIN_EMAIL": "john.doe@contoso.com",
    "SUB_NAME": "sub-platform",
}
# Where each value goes. ADO_ORG: in every text file, only as dev.azure.com/<org> (module sources, schemas, labels,
# links) or "(<org>)" (a build service's name), so a word that merely looks alike is never touched. The others only on
# the lines below, so a test fixture that merely looks alike is never touched either.
TARGETED = {
    "TENANT_ID": [("aiplz-platform/bootstrap/bootstrap.tfvars.example", r'^(tenant_id\s*=\s*)"[^"]*"')],
    "SUB_ID": [("aiplz-platform/bootstrap/bootstrap.tfvars.example", r'^(subscription_id\s*=\s*)"[^"]*"')],
    "SUB_NAME": [("aiplz-platform/bootstrap/bootstrap.tfvars.example", r'^(subscription_name\s*=\s*)"[^"]*"')],
    "ADMIN_EMAIL": [(f"aiplz-platform/environments/{env}/gateway.tfvars", r'^(apim_publisher_email\s*=\s*)"[^"]*"')
                    for env in ("dev", "prod")],
}
# Never copied in either direction: local-only files and tool caches.
LOCAL_ONLY = ["*.tfstate", "*.tfstate.*", "*.tfplan", "tfplan", "*.auto.tfvars", "*.backend.hcl", "backend.hcl",
              "*_override.tf", ".env", ".env.*", ".DS_Store"]
SKIP_DIRS = {".git", ".terraform", "__pycache__", ".pytest_cache", ".ruff_cache", ".venv", "node_modules"}

QUESTIONS = [
    # variable, question, help, check
    ("TENANT_ID", "Tenant ID", "Entra admin center > Overview > Tenant ID (a GUID)", "guid"),
    ("SUB_ID", "Subscription ID", "Azure portal > Subscriptions > your subscription (a GUID). Use one subscription "
     "for this lab only: the lab owns it", "guid"),
    ("SUB_NAME", "Subscription name", "as the portal shows it, e.g. sub-platform", "text"),
    ("ADO_ORG", "Azure DevOps organisation", "the name in https://dev.azure.com/<name>; none yet? choose the name now "
     "and create it in guide 1.6", "org"),
    ("ADMIN_EMAIL", "Your admin mailbox", "API Management needs a publisher email; no mail is sent", "email"),
    ("TENANT_DOMAIN", "Domain for the three test users", "a verified domain of your tenant, e.g. "
     "<name>.onmicrosoft.com (Entra admin center > Domain names)", "domain"),
    ("LAB", "Folder for your copies of the three repositories", "outside OneDrive and iCloud (Terraform writes "
     "working files next to the code)", "path"),
]
CHECKS = {
    "guid": (r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$",
             "a GUID like 0f8fad5b-d9cb-469f-a165-70867728950e"),
    "org": (r"^[A-Za-z0-9][A-Za-z0-9-]{0,48}[A-Za-z0-9]$", "letters, digits and hyphens"),
    "email": (r"^[^@\s]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+$", "an email address"),
    "domain": (r"^[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+$", "a domain like contoso.onmicrosoft.com"),
    "text": (r"^\S.*$", "not empty"),
    "path": (r"^\S.*$", "a folder"),
}


# ------------------------------------------------------------------------------------------------ values
def read_env(path: Path = ENV_FILE) -> dict[str, str]:
    values: dict[str, str] = {}
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            parts = shlex.split(line, comments=True)
            if len(parts) == 2 and parts[0] == "export" and "=" in parts[1]:
                key, value = parts[1].split("=", 1)
                values[key] = value
    return values


def detected() -> dict[str, str]:
    """Tenant, subscription and its name from `az account show`, if az is signed in (only offered as defaults)."""
    try:
        out = subprocess.run(["az", "account", "show", "-o", "json"], capture_output=True, text=True, timeout=30)
        account = json.loads(out.stdout) if out.returncode == 0 else {}
    except (OSError, ValueError, subprocess.TimeoutExpired):
        account = {}
    fields = (("TENANT_ID", "tenantId"), ("SUB_ID", "id"), ("SUB_NAME", "name"))
    return {key: account[field] for key, field in fields if account.get(field)}


def ask(key: str, question: str, hint: str, check: str, default: str) -> str:
    pattern, form = CHECKS[check]
    print(f"\n{question}\n  {hint}")
    while True:
        try:
            answer = input(f"  Paste it{f' [{default}]' if default else ''}: ").strip().strip('"').strip("'")
        except EOFError:
            sys.exit("\nStopped: no answer. Run it again.")
        answer = answer or default
        if key == "ADO_ORG":
            answer = re.sub(r"^https?://dev\.azure\.com/", "", answer).strip("/")
        if key == "LAB":
            answer = str(Path(os.path.expanduser(answer)).resolve())
        if key in ("TENANT_ID", "SUB_ID"):
            answer = answer.lower()
        if re.match(pattern, answer):
            synced = r"/Library/(CloudStorage|Mobile Documents)/|/(OneDrive|iCloud|Dropbox)[^/]*(/|$)"
            if key == "LAB" and re.search(synced, answer):
                print("  That folder syncs to the cloud: Terraform's working files would sync too. Pick another.")
                continue
            if key in ("TENANT_ID", "SUB_ID") and answer in PLACEHOLDER.values():
                print("  That is the guide's placeholder, not yours.")
                continue
            return answer
        print(f"  Expected {form}. Try again.")


def suffix(sub_id: str) -> str:
    """modules/naming: substr(sha256("${lower(subscription_id)}/aiplz"), 0, 5) (ADR-032)."""
    return hashlib.sha256(f"{sub_id.lower()}/aiplz".encode()).hexdigest()[:5]


def cmd_values() -> int:
    old, found = read_env(), detected()
    print(f"Your values for the AI gateway lab, saved to {ENV_FILE} (only on this computer). Press Enter to keep the "
          "value in [brackets].")
    values: dict[str, str] = {}
    for key, question, hint, check in QUESTIONS:
        default = old.get(key) or found.get(key) or {
            "SUB_NAME": "sub-platform", "LAB": str(Path.home() / "ai-gateway-lab"),
            "TENANT_DOMAIN": values.get("ADMIN_EMAIL", "@").split("@", 1)[1]}.get(key, "")
        values[key] = ask(key, question, hint, check, default)
    values["SFX"] = suffix(values["SUB_ID"])
    lines = [
        "# AI gateway lab: your values, written by lab.py values. Load them in every new terminal:",
        "#   source ~/.aiplz-lab.env",
        "setopt interactivecomments 2>/dev/null   # zsh: a pasted # starts a comment, as in bash",
        f"export LAB_REPO={shlex.quote(str(HERE.parent))}   # the public repository: the guide and the templates",
        *(f"export {k}={shlex.quote(values[k])}" for k, *_ in QUESTIONS),
        "export LOCATION=eastus2",
        f"export SFX={values['SFX']}   # name suffix from the subscription ID (ADR-032); the bootstrap prints the same",
        'export TF_PLUGIN_CACHE_DIR=/tmp/tf-plugin-cache && mkdir -p "$TF_PLUGIN_CACHE_DIR"',
    ]
    ENV_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")
    ENV_FILE.chmod(0o600)
    print(f"\nSaved {ENV_FILE}. Name suffix for your subscription: {values['SFX']}.")
    print("Now load them (and again in every new terminal):  source ~/.aiplz-lab.env")
    return 0


# ------------------------------------------------------------------------------------------------ copying
def local_only(rel: Path) -> bool:
    return bool(SKIP_DIRS.intersection(rel.parts)) or any(fnmatch.fnmatch(rel.name, p) for p in LOCAL_ONLY)


def git_files(root: Path, sub: str = "") -> list[Path] | None:
    """Files git would commit under root/sub (tracked and new, not ignored), relative to root/sub; None without git."""
    out = subprocess.run(["git", "-C", str(root), "ls-files", "-z", "--cached", "--others", "--exclude-standard",
                          "--", sub or "."], capture_output=True)
    if out.returncode != 0:
        return None
    base = Path(sub) if sub else Path()
    return sorted({Path(p).relative_to(base) for p in out.stdout.decode().split("\0") if p and (root / p).is_file()})


def walk(root: Path) -> list[Path]:
    return sorted(p.relative_to(root) for p in root.rglob("*") if p.is_file() and not local_only(p.relative_to(root)))


def rewrite(text: str, rel: str, values: dict[str, str], to_placeholders: bool) -> str:
    org_from, org_to = values["ADO_ORG"], PLACEHOLDER["ADO_ORG"]
    if not to_placeholders:
        org_from, org_to = org_to, org_from
    text = re.sub(rf"(dev\.azure\.com/|\(){re.escape(org_from)}(?![A-Za-z0-9-])", lambda m: m.group(1) + org_to, text)
    for key, places in TARGETED.items():
        for path, line in places:
            if rel == path:
                new = PLACEHOLDER[key] if to_placeholders else values[key]
                text = re.sub(line, lambda m: f'{m.group(1)}"{new}"', text, flags=re.MULTILINE)
    return text


def copy_tree(src: Path, dst: Path, files: list[Path], repo: str, values: dict[str, str], to_placeholders: bool) -> int:
    changed = 0
    for rel in files:
        if local_only(rel):
            continue
        source, target = src / rel, dst / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        raw = source.read_bytes()
        try:
            text = raw.decode("utf-8")
            data = rewrite(text, f"{repo}/{rel.as_posix()}", values, to_placeholders).encode("utf-8")
        except UnicodeDecodeError:
            data = raw
        if not target.is_file() or target.read_bytes() != data:
            target.write_bytes(data)
            changed += 1
        shutil.copymode(source, target)
    return changed


def need_values() -> dict[str, str]:
    values = read_env()
    missing = [k for k, *_ in QUESTIONS if not values.get(k)]
    if missing:
        sys.exit(f"Missing in {ENV_FILE}: {', '.join(missing)}. Run first:  python3 {Path(__file__).name} values")
    return values


def cmd_copy() -> int:
    values = need_values()
    lab = Path(values["LAB"])
    taken = [r for r in REPOS if (lab / r).exists() and any((lab / r).iterdir())]
    if taken:
        sys.exit(f"Already there, nothing copied: {', '.join(str(lab / r) for r in taken)}. Your copies exist; "
                 "to start again, move them away first.")
    for repo in REPOS:
        files = git_files(HERE.parent, f"ai-gateway-lab/{repo}") or walk(HERE / repo)
        n = copy_tree(HERE / repo, lab / repo, files, repo, values, to_placeholders=False)
        subprocess.run(["git", "init", "-q", "-b", "main", str(lab / repo)], check=True)
        print(f"copied {n:4d} files to {lab / repo} (a new git repository on main, no commit yet)")
    print(f"\nYour values are in: module sources and links (organisation {values['ADO_ORG']}), "
          "aiplz-platform/bootstrap/bootstrap.tfvars.example (tenant, subscription), "
          "aiplz-platform/environments/*/gateway.tfvars (mailbox).")
    return 0


def cmd_publish() -> int:
    values = need_values()
    lab = Path(values["LAB"])
    for repo in REPOS:
        files = git_files(lab / repo)
        if files is None:
            sys.exit(f"{lab / repo} is not a git repository: nothing published.")
        n = copy_tree(lab / repo, HERE / repo, files, repo, values, to_placeholders=True)
        gone = 0
        here = git_files(HERE.parent, f"ai-gateway-lab/{repo}")
        if here is not None:
            for rel in set(here) - set(files):
                if not local_only(rel):
                    (HERE / repo / rel).unlink()
                    gone += 1
        print(f"{repo}: {n} files updated, {gone} removed")
    leftovers = [k for k in ("TENANT_ID", "SUB_ID", "ADMIN_EMAIL") if any(
        values[k].lower() in p.read_text(encoding="utf-8", errors="ignore").lower()
        for r in REPOS for p in (HERE / r).rglob("*") if p.is_file() and not local_only(p.relative_to(HERE / r)))]
    if leftovers:
        print(f"\nWARNING: your {', '.join(leftovers)} still appear in the published files: "
              "replace them before you push.")
        return 1
    print("\nDone. Check, then commit and push from this repository:  python3 -I -B tools/check_public.py")
    return 0


def main(argv: list[str]) -> int:
    commands = {"values": cmd_values, "copy": cmd_copy, "publish": cmd_publish}
    if len(argv) != 1 or argv[0] not in commands:
        print(__doc__)
        return 2
    return commands[argv[0]]()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
