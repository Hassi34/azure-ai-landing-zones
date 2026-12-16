#!/usr/bin/env python3
"""Write a Markdown summary of a Terraform plan for the pipeline run page.

Usage: plan_summary.py <plan.json> <summary.md> <title>
"""
import json
import sys
from collections import Counter

SYMBOL = {"create": "+", "update": "~", "delete": "-", "replace": "-/+", "read": "<="}


def kind(actions):
    if actions == ["no-op"]:
        return None
    if "delete" in actions and "create" in actions:
        return "replace"
    return actions[0]


def main(plan_path, out_path, title):
    with open(plan_path, encoding="utf-8") as f:
        plan = json.load(f)

    rows = []
    counts = Counter()
    for change in plan.get("resource_changes", []):
        k = kind(change.get("change", {}).get("actions", ["no-op"]))
        if k is None or k == "read":
            continue
        counts[k] += 1
        rows.append(f"| `{SYMBOL[k]}` | {k} | `{change['address']}` |")

    lines = [f"## {title}", ""]
    if not rows:
        lines.append("No changes.")
    else:
        lines.append(
            f"**{counts['create']} to add, {counts['update']} to change, "
            f"{counts['replace']} to replace, {counts['delete']} to destroy.**"
        )
        lines += ["", "| | Action | Resource |", "|---|---|---|", *rows]

    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    if len(sys.argv) != 4:
        print(__doc__)
        sys.exit(2)
    main(*sys.argv[1:])
