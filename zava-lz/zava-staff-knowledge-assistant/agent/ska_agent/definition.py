"""Load agent/agent.yaml and build the Foundry prompt agent definition (ska ADR-0103, ADR-0104, ADR-0105).

`resolve()` produces a plain, SDK-independent description of the agent; its SHA-256 decides whether a new
agent version is needed. `to_sdk()` turns it into azure-ai-projects models.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path

import yaml

AGENT_DIR = Path(__file__).resolve().parent.parent
NAME_PATTERN = re.compile(r"^[a-z][a-z0-9-]{1,62}$")
QUERY_TYPES = ("simple", "semantic", "vector", "vector_simple_hybrid", "vector_semantic_hybrid")
PROTOCOLS = ("responses", "a2a")
# Tools a Corp-PHI agent must never carry (ai-platform ADR-0024): web grounding and anything that leaves
# the landing zone's knowledge.
FORBIDDEN_KEYS = ("bing", "web_search", "browser", "openapi", "mcp", "code_interpreter")


class DefinitionError(ValueError):
    """agent.yaml breaks a rule."""


@dataclass(frozen=True)
class ResolvedAgent:
    name: str
    description: str
    model: str
    instructions: str
    knowledge: tuple[dict, ...]  # {index, query_type, top_k, connection}
    protocols: tuple[str, ...]
    agent_card: dict
    metadata: dict

    def fingerprint(self) -> str:
        """SHA-256 of everything that shapes the agent version (not the endpoint or card)."""
        payload = {
            "description": self.description,
            "model": self.model,
            "instructions": self.instructions,
            "knowledge": list(self.knowledge),
        }
        return hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()


def load_spec(path: Path = AGENT_DIR / "agent.yaml") -> dict:
    spec = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(spec, dict):
        raise DefinitionError("agent.yaml must be a mapping")
    text = json.dumps(spec).lower()
    for key in FORBIDDEN_KEYS:
        if f'"{key}' in text:
            raise DefinitionError(f"agent.yaml mentions {key!r}: Corp-PHI agents use the knowledge tool only")
    return spec


def resolve(spec: dict, release: dict, sharepoint_enabled: bool, agent_dir: Path = AGENT_DIR,
            vectorised: bool = True) -> ResolvedAgent:
    """Combine agent.yaml with the environment's infrastructure values.

    Without vectorisation (knowledge settings `vectorisation: none`, the fallback of ska ADR-0107) the
    indexes have no vector field, so vector query types fall back to `semantic`.
    """
    name = spec.get("name", "")
    if not NAME_PATTERN.match(name):
        raise DefinitionError(f"agent name {name!r}: lower-case letters, digits and hyphens, 2-63 characters")
    instructions = (agent_dir / spec["instructions_file"]).read_text(encoding="utf-8").strip()
    if not instructions:
        raise DefinitionError("instructions are empty")

    prefix = release["model_prefix"]
    if not prefix.endswith("/"):
        raise DefinitionError(f"model_prefix {prefix!r} must end with '/' (<connection>/)")
    model = f"{prefix}{spec['model']}"

    knowledge = []
    for tool in spec.get("knowledge", []):
        if tool.get("requires_sharepoint") and not sharepoint_enabled:
            continue
        if tool["query_type"] not in QUERY_TYPES:
            raise DefinitionError(f"{tool['key']}: query_type must be one of {QUERY_TYPES}")
        if not 1 <= int(tool["top_k"]) <= 20:
            raise DefinitionError(f"{tool['key']}: top_k must be between 1 and 20")
        query_type = tool["query_type"] if vectorised or not tool["query_type"].startswith("vector") else "semantic"
        knowledge.append({
            "index": tool["index"],
            "query_type": query_type,
            "top_k": int(tool["top_k"]),
            "connection": release["search_connection_name"],
        })
    if not knowledge:
        raise DefinitionError("the assistant needs at least one knowledge index")

    protocols = tuple(spec.get("endpoint", {}).get("protocols", ["responses"]))
    unknown = [p for p in protocols if p not in PROTOCOLS]
    if unknown:
        raise DefinitionError(f"unsupported endpoint protocols: {unknown}")

    metadata = {str(k): str(v) for k, v in (spec.get("metadata") or {}).items()}
    return ResolvedAgent(
        name=name,
        description=spec.get("description", ""),
        model=model,
        instructions=instructions,
        knowledge=tuple(knowledge),
        protocols=protocols,
        agent_card=spec.get("agent_card") or {},
        metadata=metadata,
    )


def to_sdk(agent: ResolvedAgent, connection_ids: dict[str, str]):
    """PromptAgentDefinition with one Azure AI Search tool per knowledge index (azure-ai-projects 2.x)."""
    from azure.ai.projects.models import (
        AISearchIndexResource,
        AzureAISearchTool,
        AzureAISearchToolResource,
        PromptAgentDefinition,
    )

    tools = [
        AzureAISearchTool(
            azure_ai_search=AzureAISearchToolResource(
                indexes=[
                    AISearchIndexResource(
                        project_connection_id=connection_ids[k["connection"]],
                        index_name=k["index"],
                        query_type=k["query_type"],
                        top_k=k["top_k"],
                    )
                ]
            )
        )
        for k in agent.knowledge
    ]
    return PromptAgentDefinition(model=agent.model, instructions=agent.instructions, tools=tools)


def endpoint_config(agent: ResolvedAgent, version: str):
    """Route all traffic to `version` and enable the configured protocols."""
    from azure.ai.projects.models import (
        A2AProtocolConfiguration,
        AgentEndpointConfig,
        FixedRatioVersionSelectionRule,
        ProtocolConfiguration,
        ResponsesProtocolConfiguration,
        VersionSelector,
    )

    protocols = {}
    if "responses" in agent.protocols:
        protocols["responses"] = ResponsesProtocolConfiguration()
    if "a2a" in agent.protocols:
        protocols["a2a"] = A2AProtocolConfiguration()
    return AgentEndpointConfig(
        version_selector=VersionSelector(
            version_selection_rules=[FixedRatioVersionSelectionRule(agent_version=version, traffic_percentage=100)]
        ),
        protocol_configuration=ProtocolConfiguration(**protocols),
    )


def agent_card(agent: ResolvedAgent):
    from azure.ai.projects.models import AgentCard, AgentCardSkill

    card = agent.agent_card
    return AgentCard(
        version=str(card.get("version", "1.0.0")),
        description=card.get("description", agent.description),
        skills=[
            AgentCardSkill(
                id=s["id"], name=s["name"], description=s.get("description", ""),
                tags=list(s.get("tags", [])), examples=list(s.get("examples", [])),
            )
            for s in card.get("skills", [])
        ],
    )
