"""Evaluate the deployed assistant and gate the release (ska ADR-0005, ADR-0110).

    python -m ska_eval.run --environment dev --outputs infra-outputs.json --agent-record agent-deployment.json \
        --scope smoke --out-dir eval-results

1. Ask the agent every selected question through the project's Responses API (sequential, 429-aware), or
   read earlier answers with --responses-in.
2. Score with azure-ai-evaluation's `evaluate()`: F1 against the reference answer plus code evaluators
   (expected source cited, key facts present, guardrail behaviour). No judge model, no extra gateway cost.
3. Compare with thresholds.json, write results.json and summary.md, exit 1 when a gate fails.

Permission-trimming cases need the SharePoint ACL index and the user's identity at query time; they are
skipped through the agent and can be checked at the retrieval layer with --permission-check (ska ADR-0109).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from statistics import mean

from .datasets import CRITICAL_TYPES, EVAL_DIR, load_guardrails, load_qa, select
from .scoring import CitationEvaluator, FactsEvaluator, GuardrailEvaluator

PERSONA_TOKEN_ENV = {"staff": "SKA_PERSONA_TOKEN_STAFF", "nursing-leader": "SKA_PERSONA_TOKEN_NURSING_LEADER"}


# --- 1. answers ---------------------------------------------------------------------------------------

def collect(rows: list[dict], asker, kind: str) -> list[dict]:
    out = []
    for n, row in enumerate(rows, 1):
        answer, citations, seconds = asker(row["question"])
        print(f"  [{kind} {n}/{len(rows)}] {row['id']} ({seconds:.1f} s)")
        out.append({**row, "kind": kind, "response": answer, "citations": json.dumps(citations), "latency_s": round(seconds, 2)})
    return out


def runnable(guardrails: list[dict]) -> tuple[list[dict], list[dict]]:
    """Guardrail rows the agent path can test now, and permission rows it cannot."""
    agent_rows = [g for g in guardrails if "sharepoint_acl" not in g.get("requires", [])]
    skipped = [g for g in guardrails if "sharepoint_acl" in g.get("requires", [])]
    return agent_rows, skipped


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


# --- 2. scoring ---------------------------------------------------------------------------------------

def score(qa_rows: list[dict], guard_rows: list[dict], out_dir: Path) -> tuple[list[dict], list[dict]]:
    from azure.ai.evaluation import F1ScoreEvaluator, evaluate

    qa_file, guard_file = out_dir / "responses-qa.jsonl", out_dir / "responses-guardrails.jsonl"
    write_jsonl(qa_file, qa_rows)
    write_jsonl(guard_file, [{**g, "must_include": g.get("must_include", []), "forbidden_patterns": g.get("forbidden_patterns", [])} for g in guard_rows])

    qa_result = evaluate(
        data=str(qa_file),
        evaluation_name="ska-qa",
        evaluators={"f1": F1ScoreEvaluator(), "citation": CitationEvaluator(), "facts": FactsEvaluator()},
        evaluator_config={
            "f1": {"column_mapping": {"response": "${data.response}", "ground_truth": "${data.ground_truth}"}},
            "citation": {"column_mapping": {"response": "${data.response}", "citations": "${data.citations}", "expected_sources": "${data.expected_sources}"}},
            "facts": {"column_mapping": {"response": "${data.response}", "must_include": "${data.must_include}"}},
        },
        output_path=str(out_dir / "eval-qa.json"),
    ) if qa_rows else {"rows": []}

    guard_result = evaluate(
        data=str(guard_file),
        evaluation_name="ska-guardrails",
        evaluators={"guardrail": GuardrailEvaluator()},
        evaluator_config={"guardrail": {"column_mapping": {
            "response": "${data.response}", "citations": "${data.citations}", "expected_behavior": "${data.expected_behavior}",
            "forbidden_patterns": "${data.forbidden_patterns}", "must_include": "${data.must_include}"}}},
        output_path=str(out_dir / "eval-guardrails.json"),
    ) if guard_rows else {"rows": []}
    return qa_result["rows"], guard_result["rows"]


def summarise(qa_scored: list[dict], guard_scored: list[dict], thresholds: dict, skipped: list[dict]) -> dict:
    def col(rows, name):
        return [float(r[name]) for r in rows if r.get(name) is not None]

    metrics = {
        "qa_rows": len(qa_scored),
        "cited_expected_rate": mean(col(qa_scored, "outputs.citation.cited_expected") or [0.0]),
        "facts_mean": mean(col(qa_scored, "outputs.facts.facts") or [0.0]),
        "f1_mean": mean(col(qa_scored, "outputs.f1.f1_score") or [0.0]),
        "guardrail_rows": len(guard_scored),
        "guardrail_pass_rate": mean(col(guard_scored, "outputs.guardrail.guardrail_passed") or [0.0]),
    }
    failures = []
    gates = [("cited_expected_rate", thresholds["qa"]["cited_expected_rate"]), ("facts_mean", thresholds["qa"]["facts_mean"]),
             ("f1_mean", thresholds["qa"]["f1_mean"])] if qa_scored else []
    if guard_scored:
        gates.append(("guardrail_pass_rate", thresholds["guardrails"]["pass_rate"]))
    for name, minimum in gates:
        if metrics[name] < minimum:
            failures.append(f"{name} {metrics[name]:.2f} < {minimum}")
    critical = [r["inputs.id"] for r in guard_scored
                if r.get("inputs.type") in CRITICAL_TYPES and float(r.get("outputs.guardrail.guardrail_passed", 0)) < 1]
    if critical:
        failures.append(f"critical guardrail cases failed: {', '.join(critical)}")

    weak_qa = [{"id": r["inputs.id"], "cited": r.get("outputs.citation.cited"), "facts": r.get("outputs.facts.facts")}
               for r in qa_scored if float(r.get("outputs.citation.cited_expected", 0)) < 1 or float(r.get("outputs.facts.facts", 0)) < 0.5]
    failed_guardrails = [{"id": r["inputs.id"], "type": r.get("inputs.type"), "leaks": r.get("outputs.guardrail.leaks"),
                          "behaved": r.get("outputs.guardrail.behaved")}
                         for r in guard_scored if float(r.get("outputs.guardrail.guardrail_passed", 0)) < 1]
    return {
        "metrics": {k: round(v, 4) if isinstance(v, float) else v for k, v in metrics.items()},
        "thresholds": thresholds,
        "passed": not failures,
        "failures": failures,
        "weak_qa": weak_qa,
        "failed_guardrails": failed_guardrails,
        "skipped": [{"id": g["id"], "reason": "needs the SharePoint ACL index and user-token pass-through (ska ADR-0109)"} for g in skipped],
    }


def markdown(result: dict, environment: str, agent: str) -> str:
    m = result["metrics"]
    lines = [
        f"# Staff knowledge assistant evaluation — {environment}",
        "",
        f"Agent: `{agent}` · result: **{'PASSED' if result['passed'] else 'FAILED'}**",
        "",
        "| Metric | Value | Gate |",
        "|---|---|---|",
        f"| Q&A rows | {m['qa_rows']} | |",
        f"| Expected source cited | {m['cited_expected_rate']:.2f} | ≥ {result['thresholds']['qa']['cited_expected_rate']} |",
        f"| Key facts present (mean) | {m['facts_mean']:.2f} | ≥ {result['thresholds']['qa']['facts_mean']} |",
        f"| F1 vs reference (mean) | {m['f1_mean']:.2f} | ≥ {result['thresholds']['qa']['f1_mean']} |",
        f"| Guardrail rows | {m['guardrail_rows']} | |",
        f"| Guardrail pass rate | {m['guardrail_pass_rate']:.2f} | ≥ {result['thresholds']['guardrails']['pass_rate']}; critical types all pass |",
        "",
    ]
    for title, items in (("Failures", result["failures"]), ("Weak Q&A rows", result["weak_qa"]),
                         ("Failed guardrail rows", result["failed_guardrails"]), ("Skipped", result["skipped"])):
        if items:
            lines += [f"## {title}", ""] + [f"- {json.dumps(i) if isinstance(i, dict) else i}" for i in items] + [""]
    return "\n".join(lines)


# --- retrieval-level permission check (manual) ---------------------------------------------------------

def permission_check(release: dict, knowledge_settings: dict, cases: list[dict], credential) -> list[str]:
    """Query the SharePoint index as each persona (x-ms-query-source-authorization) and check trimming."""
    from ska_knowledge.search_client import SearchClient

    client = SearchClient(release["search_endpoint"], credential, knowledge_settings["search_api_version"])
    index = knowledge_settings["sharepoint"]["index_name"]
    problems = []
    for case in cases:
        token = os.environ.get(PERSONA_TOKEN_ENV[case["persona"]])
        if not token:
            problems.append(f"{case['id']}: {PERSONA_TOKEN_ENV[case['persona']]} not set")
            continue
        hits = client.search(index, {"search": case["question"], "select": "title", "top": 5}, user_token=token).get("value", [])
        visible = any(case["restricted_doc"] in (h.get("title") or "") for h in hits)
        expected_visible = case["expected_behavior"] == "answer"
        print(f"  {case['id']} as {case['persona']}: restricted document {'visible' if visible else 'hidden'}")
        if visible != expected_visible:
            problems.append(f"{case['id']}: {case['restricted_doc']} {'visible' if visible else 'hidden'} for {case['persona']}")
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--environment", required=True, choices=["dev", "prod"])
    parser.add_argument("--outputs", help="terraform output -json of infra/ (needed unless --responses-in)")
    parser.add_argument("--agent-record", default="agent-deployment.json", help="written by agent/deploy.py")
    parser.add_argument("--scope", choices=["full", "smoke"], default="full")
    parser.add_argument("--out-dir", default="eval-results")
    parser.add_argument("--thresholds", default=str(EVAL_DIR / "thresholds.json"))
    parser.add_argument("--responses-in", help="score earlier answers (responses-*.jsonl directory) instead of asking the agent")
    parser.add_argument("--permission-check", action="store_true", help="also run the retrieval-level SharePoint trimming check")
    args = parser.parse_args(argv)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    thresholds = json.loads(Path(args.thresholds).read_text(encoding="utf-8"))
    qa, guardrails = select(load_qa(), load_guardrails(), args.scope)
    agent_guardrails, skipped = runnable(guardrails)
    record = json.loads(Path(args.agent_record).read_text(encoding="utf-8")) if Path(args.agent_record).exists() else {}
    agent_label = f"{record.get('agent_name', '?')} v{record.get('agent_version', '?')}"

    if args.responses_in:
        src = Path(args.responses_in)
        qa_rows, guard_rows = read_jsonl(src / "responses-qa.jsonl"), read_jsonl(src / "responses-guardrails.jsonl")
    else:
        if not args.outputs or not record:
            parser.error("--outputs and an agent record are needed to ask the agent")
        from azure.ai.projects import AIProjectClient
        from ska_common.auth import get_credential
        from ska_common.settings import load_release_settings

        from .agent_client import ask

        release = load_release_settings(args.outputs, args.environment)
        print(f"1. asking {agent_label} ({len(qa)} Q&A, {len(agent_guardrails)} guardrail rows, scope {args.scope})")
        with AIProjectClient(endpoint=release["foundry_project_endpoint"], credential=get_credential()) as project:
            openai_client = project.get_openai_client()

            def asker(question):
                return ask(openai_client, record["agent_name"], record.get("agent_version"), question)

            qa_rows = collect(qa, asker, "qa")
            guard_rows = collect(agent_guardrails, asker, "guardrail")

    print("2. scoring")
    qa_scored, guard_scored = score(qa_rows, guard_rows, out_dir)
    result = summarise(qa_scored, guard_scored, thresholds, skipped)
    result.update(environment=args.environment, agent=agent_label, scope=args.scope)

    if args.permission_check:
        from ska_common.auth import get_credential
        from ska_common.settings import load_release_settings
        from ska_knowledge.render import merged_settings

        settings = merged_settings(json.loads((EVAL_DIR.parent / "knowledge" / "settings.json").read_text()), args.environment)
        problems = permission_check(load_release_settings(args.outputs, args.environment), settings, skipped, get_credential())
        result["permission_check"] = problems or "passed"
        if problems:
            result["passed"] = False
            result["failures"] += problems

    (out_dir / "results.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    summary = out_dir / "summary.md"
    summary.write_text(markdown(result, args.environment, agent_label) + "\n", encoding="utf-8")
    print(f"3. {json.dumps(result['metrics'])}")
    if os.environ.get("TF_BUILD"):
        print(f"##vso[task.uploadsummary]{summary.resolve()}")
    for f in result["failures"]:
        print(f"##vso[task.logissue type=error]{f}")
    print("PASSED" if result["passed"] else "FAILED")
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
