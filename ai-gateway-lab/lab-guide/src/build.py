"""Render the AI gateway lab guide.   Usage:  python3 build.py            (every page + home)
                                              python3 build.py p05 p07    (only some pages, no home)
Values: data.py · primitives and templates: lib.py · building blocks: kit.py · pages: pages_a.py … pages_f.py
Output: the parent folder, ai-gateway-lab/lab-guide/ (self-contained HTML; CSS and JS inlined; works offline)."""
import importlib
import os
import shlex
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
OUT = os.environ.get("LAB_GUIDE_OUT", os.path.dirname(HERE))  # default: lab-guide/ (this folder's parent)

from lib import NAV  # noqa: E402

MODULES = ["pages_a", "pages_b", "pages_c", "pages_d", "pages_e", "pages_f"]
FILES = {f"p{f[:2]}": f for f, _, _ in NAV}

# The sources hold example values, never a real tenant, subscription, mailbox or Azure DevOps organisation (this folder
# is in a public repository). Each developer's own values are in ~/.aiplz-lab.env, written by
# `python3 ai-gateway-lab/lab.py values` (guide 1.2); the pages built on their computer show those instead, so every
# command and name in the guide is theirs. Without that file, or with LAB_GUIDE_PUBLIC=1, the pages keep the examples.
# The built pages are git-ignored for that reason. An example value is replaced wherever it occurs: don't use one
# (contoso.com, a23d5, 11111111-…, $HOME/LandingZones) for anything else in the sources.
ENV_FILE = os.environ.get("LAB_ENV_FILE", os.path.expanduser("~/.aiplz-lab.env"))
REPO_ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))   # the folder that was cloned (it holds setup.sh)
# example in the sources -> the variable of ~/.aiplz-lab.env that replaces it
EXAMPLES = {
    "11111111-1111-4111-8111-111111111111": "TENANT_ID",
    "22222222-2222-4222-8222-222222222222": "SUB_ID",
    "john.doe@contoso.com": "ADMIN_EMAIL",
    "contoso-healthcare": "ADO_ORG",
    "contoso.com": "TENANT_DOMAIN",
    "a23d5": "SFX",
}
EXAMPLE_REPO_DIR = "$HOME/LandingZones"   # pages_e.REPO_DIR: where the guide assumes the public repository was cloned


def read_env(path):
    values = {}
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            parts = shlex.split(line, comments=True)
            if len(parts) == 2 and parts[0] == "export" and "=" in parts[1]:
                key, value = parts[1].split("=", 1)
                values[key] = value
    return values


def private_values():
    """[(example, the developer's value)], longest example first (an address before its domain); [] for a public build."""
    if os.environ.get("LAB_GUIDE_PUBLIC") == "1" or not os.path.isfile(ENV_FILE):
        return []
    env = read_env(ENV_FILE)
    pairs = [(example, env[var]) for example, var in EXAMPLES.items() if env.get(var)]
    pairs += [(example[:8] + "-…", env[var][:8] + "-…") for example, var in EXAMPLES.items()
              if var in ("TENANT_ID", "SUB_ID") and env.get(var)]
    home = os.path.expanduser("~")
    if REPO_ROOT != os.path.join(home, "LandingZones"):
        root = REPO_ROOT.replace(home, "$HOME", 1) if REPO_ROOT.startswith(home + os.sep) else REPO_ROOT
        pairs.append((EXAMPLE_REPO_DIR, root))
    return sorted(pairs, key=lambda kv: -len(kv[0]))


def localise(text, values):
    for placeholder, real in values:
        text = text.replace(placeholder, real)
    return text


def main():
    only = set(sys.argv[1:])
    values = private_values()
    os.makedirs(OUT, exist_ok=True)
    built, missing = [], []
    for key, fname in FILES.items():
        if only and key not in only:
            continue
        fn = None
        for m in MODULES:
            try:
                mod = importlib.import_module(m)
            except ModuleNotFoundError as e:
                if e.name == m:
                    continue
                raise
            except Exception as e:  # noqa: BLE001 — a full build (no arguments) must not hide a broken module
                if not only:
                    raise
                print(f"skipped {m} ({type(e).__name__}: {e})")
                continue
            fn = getattr(mod, key, None) or fn
        if fn is None:
            missing.append(fname)
            continue
        with open(os.path.join(OUT, fname), "w", encoding="utf-8") as fh:
            fh.write(localise(fn(), values))
        built.append(fname)
    if not only:
        idx = importlib.import_module("index_page")
        with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as fh:
            fh.write(localise(idx.render(OUT), values))
        built.append("index.html")
    print("built:", ", ".join(built) or "nothing")
    print("values:", f"yours ({len(values)} from {ENV_FILE})" if values else "examples (no ~/.aiplz-lab.env)")
    if missing:
        print("not written yet:", ", ".join(missing))


if __name__ == "__main__":
    main()
