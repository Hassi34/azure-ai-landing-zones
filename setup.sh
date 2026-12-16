#!/usr/bin/env bash
# Set up this repository on a computer, once. Run from anywhere:   bash setup.sh
#   1. the Microsoft reference repositories, at the commits this work was checked against;
#   2. your values: tenant, subscription, Azure DevOps organisation, mailbox… (ai-gateway-lab/lab.py values asks for
#      each one and saves them in ~/.aiplz-lab.env, on this computer only);
#   3. the lab guide's pages, built with your values (git-ignored);
#   4. a pre-push hook that runs tools/check_public.py, so your values never reach the public repository.
# Then open ai-gateway-lab/lab-guide/index.html and follow 12 · Setup guide from 1.1. Safe to run again: what is
# already there is kept.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

clone_pinned() { # <folder> <url> <commit>
  if [ -d "$1/.git" ]; then echo "keep   $1"; return; fi
  git clone --quiet "$2" "$1"
  git -C "$1" -c advice.detachedHead=false checkout --quiet "$3"   # for the latest: git -C "$1" switch main && git pull
  echo "clone  $1 @ ${3:0:7}"
}

# 1. Microsoft reference repositories (public, GitHub)
clone_pinned Enterprise-Scale                  https://github.com/Azure/Enterprise-Scale.git                  82995d90990fd32efe5cf5bbd20e7b76afc4141c
clone_pinned agent-landing-zone                https://github.com/Azure/agent-landing-zone.git                3c7fbeff9270f493852ed2ef0382126d0aa39f0b
clone_pinned terraform-ai-gateway-landing-zone https://github.com/Azure/terraform-ai-gateway-landing-zone.git f87e3a72b0bb79bc7794b9ad13cc409067c7423c

# 2. Your values (asked once; run "python3 ai-gateway-lab/lab.py values" again any time to change one)
if [ -f "$HOME/.aiplz-lab.env" ]; then
  echo "keep   ~/.aiplz-lab.env (your values)"
elif [ -t 0 ]; then
  python3 -I -B ai-gateway-lab/lab.py values
else
  echo "skip   your values: run  python3 ai-gateway-lab/lab.py values  in a terminal (guide 1.2)"
fi

# 3. The guide's pages (git-ignored: they carry your values)
python3 -I -B ai-gateway-lab/lab-guide/src/build.py | tail -1

# 4. Privacy check before every push
if [ -d .git ] && [ ! -e .git/hooks/pre-push ]; then
  printf '#!/bin/sh\nexec python3 -I -B "$(git rev-parse --show-toplevel)/tools/check_public.py"\n' > .git/hooks/pre-push
  chmod +x .git/hooks/pre-push
  echo "hook   pre-push runs tools/check_public.py"
fi

echo
echo "Next: open ai-gateway-lab/lab-guide/index.html and follow 12 · Setup guide from 1.1."
echo "      Step 1.2 copies the three repositories, with your values, into your own folder:"
echo "      python3 ai-gateway-lab/lab.py copy"
