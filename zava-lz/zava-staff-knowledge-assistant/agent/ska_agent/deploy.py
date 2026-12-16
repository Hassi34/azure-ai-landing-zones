"""Create or update the assistant's Foundry prompt agent (ska ADR-0103).

    python -m ska_agent.deploy --environment dev --outputs infra-outputs.json [--record agent-deployment.json]

1. Resolve agent.yaml with the environment's values (model `<model_prefix>gpt-5-nano`, Search connection).
2. Compare its fingerprint with the latest version's `definition_sha256` metadata; create a new version only
   when something changed (or with --force).
3. Point the agent endpoint at that version (100 %), with the Responses and A2A protocols and the agent card.
4. Write a deployment record (name, version, fingerprint) for the evaluation step.

Foundry agents are data-plane objects (no ARM resource type), so this runs after `terraform apply` with the
release identity (Azure AI User on the project, ska ADR-0101).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from ska_common.auth import get_credential
from ska_common.settings import load_release_settings

from .definition import AGENT_DIR, ResolvedAgent, agent_card, endpoint_config, load_spec, resolve, to_sdk

KNOWLEDGE_SETTINGS = AGENT_DIR.parent / "knowledge" / "settings.json"


def knowledge_options(settings_path: Path, environment: str) -> tuple[bool, bool]:
    """(SharePoint enabled, vectorised) for the environment, from knowledge/settings.json."""
    settings = json.loads(settings_path.read_text(encoding="utf-8"))
    env = settings.get("environments", {}).get(environment, {})
    sharepoint = bool(env.get("sharepoint", {}).get("enabled", settings["sharepoint"]["enabled"]))
    vectorised = env.get("vectorisation", settings.get("vectorisation", "gateway")) == "gateway"
    return sharepoint, vectorised


def latest_version(project, name: str):
    """The newest version of the agent, or None when the agent does not exist yet."""
    from azure.core.exceptions import ResourceNotFoundError

    try:
        return next(iter(project.agents.list_versions(name, limit=1, order="desc")), None)
    except ResourceNotFoundError:
        return None


def version_metadata(agent: ResolvedAgent, environment: str) -> dict[str, str]:
    return {
        **agent.metadata,
        "environment": environment,
        "definition_sha256": agent.fingerprint(),
        "git_commit": os.environ.get("BUILD_SOURCEVERSION", "local")[:40],
        "managed_by": "zava-staff-knowledge-assistant/agent",
    }


def deploy(project, agent: ResolvedAgent, environment: str, force: bool = False) -> dict:
    """Create a version if needed and route the endpoint to it; return the deployment record."""
    connection_ids = {name: project.connections.get(name).id for name in {k["connection"] for k in agent.knowledge}}
    fingerprint = agent.fingerprint()

    current = latest_version(project, agent.name)
    current_sha = (getattr(current, "metadata", None) or {}).get("definition_sha256") if current else None
    if current is not None and current_sha == fingerprint and not force:
        version, created = current.version, False
        print(f"  {agent.name}: version {version} already matches {fingerprint[:12]}")
    else:
        details = project.agents.create_version(
            agent.name,
            definition=to_sdk(agent, connection_ids),
            description=agent.description,
            metadata=version_metadata(agent, environment),
        )
        version, created = details.version, True
        print(f"  {agent.name}: created version {version} ({fingerprint[:12]})")

    project.agents.update_details(agent.name, agent_endpoint=endpoint_config(agent, version), agent_card=agent_card(agent))
    print(f"  endpoint → version {version} (100 %), protocols {', '.join(agent.protocols)}")
    return {"agent_name": agent.name, "agent_version": version, "created": created, "definition_sha256": fingerprint, "model": agent.model}


def current_record(project, agent: ResolvedAgent) -> dict:
    """Record of the latest version as deployed, for an evaluation-only run."""
    current = latest_version(project, agent.name)
    if current is None:
        raise SystemExit(f"{agent.name} has no version yet: deploy the agent first")
    sha = (getattr(current, "metadata", None) or {}).get("definition_sha256", "")
    if sha != agent.fingerprint():
        print(f"##vso[task.logissue type=warning]{agent.name} v{current.version} differs from agent.yaml in this commit")
    return {"agent_name": agent.name, "agent_version": current.version, "created": False, "definition_sha256": sha, "model": agent.model}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--environment", required=True, choices=["dev", "prod"])
    parser.add_argument("--outputs", required=True, help="terraform output -json of infra/ (release_settings)")
    parser.add_argument("--spec", default=str(AGENT_DIR / "agent.yaml"))
    parser.add_argument("--knowledge-settings", default=str(KNOWLEDGE_SETTINGS))
    parser.add_argument("--record", default="agent-deployment.json", help="deployment record for evaluation/run.py")
    parser.add_argument("--force", action="store_true", help="create a new version even if nothing changed")
    parser.add_argument("--dry-run", action="store_true", help="print the resolved definition; no Azure calls")
    parser.add_argument("--record-current", action="store_true",
                        help="change nothing; write the record of the latest version (evaluation without a deploy)")
    args = parser.parse_args(argv)

    release = load_release_settings(args.outputs, args.environment)
    sharepoint, vectorised = knowledge_options(Path(args.knowledge_settings), args.environment)
    agent = resolve(load_spec(Path(args.spec)), release, sharepoint, vectorised=vectorised)

    if args.dry_run:
        print(json.dumps({"name": agent.name, "model": agent.model, "knowledge": agent.knowledge,
                          "protocols": agent.protocols, "fingerprint": agent.fingerprint()}, indent=2))
        return 0

    from azure.ai.projects import AIProjectClient

    with AIProjectClient(endpoint=release["foundry_project_endpoint"], credential=get_credential()) as project:
        if args.record_current:
            record = current_record(project, agent)
        else:
            record = deploy(project, agent, args.environment, force=args.force)
    Path(args.record).write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(f"agent deployed: {record['agent_name']} v{record['agent_version']} → {args.record}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
