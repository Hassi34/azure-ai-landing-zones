"""Unit tests for agent/ (no Azure access). Run: python -m unittest discover -s agent/tests"""

from __future__ import annotations

import copy
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import yaml

from ska_agent import definition
from ska_agent.deploy import deploy, knowledge_options, version_metadata

RELEASE = {
    "environment": "dev",
    "model_prefix": "ai-gateway/",
    "search_connection_name": "srch-ska-dev-eus2-1a2b",
}

try:  # The SDK tests run where requirements.txt is installed (CI); they are skipped elsewhere.
    import azure.ai.projects.models as sdk_models
except ImportError:  # pragma: no cover
    sdk_models = None


def resolved(sharepoint: bool = False, spec: dict | None = None) -> definition.ResolvedAgent:
    return definition.resolve(spec or definition.load_spec(), RELEASE, sharepoint)


class DefinitionTests(unittest.TestCase):
    def test_model_goes_through_the_gateway_connection(self):
        self.assertEqual(resolved().model, "ai-gateway/gpt-5-nano")

    def test_blob_index_only_unless_sharepoint_is_enabled(self):
        self.assertEqual([k["index"] for k in resolved().knowledge], ["ska-knowledge"])
        self.assertEqual([k["index"] for k in resolved(sharepoint=True).knowledge], ["ska-knowledge", "ska-sharepoint"])
        self.assertTrue(all(k["connection"] == "srch-ska-dev-eus2-1a2b" for k in resolved(True).knowledge))

    def test_instructions_carry_the_guardrails(self):
        text = resolved().instructions
        for phrase in ("only** from the documents", "Cite every factual statement", "Clinical decisions",
                       "no web access", "Requests about a specific patient", "Out-of-scope"):
            self.assertIn(phrase, text)

    def test_web_grounding_and_other_tools_are_refused(self):
        spec = definition.load_spec()
        for tool in ("bing_grounding", "web_search", "mcp_server", "code_interpreter"):
            bad = copy.deepcopy(spec)
            bad["tools"] = [{"type": tool}]
            with self.subTest(tool=tool), tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "agent.yaml"
                path.write_text(yaml.safe_dump(bad), encoding="utf-8")
                with self.assertRaisesRegex(definition.DefinitionError, "Corp-PHI"):
                    definition.load_spec(path)

    def test_fingerprint_changes_with_instructions_but_not_with_card(self):
        a = resolved()
        b = definition.ResolvedAgent(**{**a.__dict__, "instructions": a.instructions + "\nExtra."})
        c = definition.ResolvedAgent(**{**a.__dict__, "agent_card": {"version": "9"}})
        self.assertNotEqual(a.fingerprint(), b.fingerprint())
        self.assertEqual(a.fingerprint(), c.fingerprint())

    def test_invalid_values_are_rejected(self):
        spec = definition.load_spec()
        for change, message in (
            ({"name": "Bad Name"}, "agent name"),
            ({"knowledge": [{"key": "x", "index": "i", "query_type": "fuzzy", "top_k": 5}]}, "query_type"),
            ({"knowledge": [{"key": "x", "index": "i", "query_type": "simple", "top_k": 50}]}, "top_k"),
            ({"endpoint": {"protocols": ["activity"]}}, "protocols"),
        ):
            with self.subTest(change=change), self.assertRaisesRegex(definition.DefinitionError, message):
                definition.resolve({**spec, **change}, RELEASE, False)
        with self.assertRaisesRegex(definition.DefinitionError, "model_prefix"):
            definition.resolve(spec, {**RELEASE, "model_prefix": "ai-gateway"}, False)

    def test_switches_follow_knowledge_settings(self):
        path = definition.AGENT_DIR.parent / "knowledge" / "settings.json"
        vectorised = json.loads(path.read_text())["vectorisation"] == "gateway"
        self.assertEqual(knowledge_options(path, "dev"), (False, vectorised))

    def test_without_vectorisation_queries_fall_back_to_semantic(self):
        agent = definition.resolve(definition.load_spec(), RELEASE, False, vectorised=False)
        self.assertEqual([k["query_type"] for k in agent.knowledge], ["semantic"])

    def test_version_metadata_fits_service_limits(self):
        meta = version_metadata(resolved(), "dev")
        self.assertLessEqual(len(meta), 16)
        self.assertTrue(all(len(k) <= 64 and len(v) <= 512 for k, v in meta.items()))
        self.assertEqual(meta["data_classification"], "PHI")


@unittest.skipIf(sdk_models is None, "azure-ai-projects not installed")
class SdkTests(unittest.TestCase):
    def test_prompt_agent_definition_has_one_search_tool_per_index(self):
        sdk = definition.to_sdk(resolved(True), {"srch-ska-dev-eus2-1a2b": "/subscriptions/x/connections/srch"})
        body = sdk.as_dict()
        self.assertEqual(body["kind"], "prompt")
        self.assertEqual(body["model"], "ai-gateway/gpt-5-nano")
        self.assertEqual([t["type"] for t in body["tools"]], ["azure_ai_search", "azure_ai_search"])
        index = body["tools"][0]["azure_ai_search"]["indexes"][0]
        self.assertEqual(index, {"project_connection_id": "/subscriptions/x/connections/srch", "index_name": "ska-knowledge",
                                 "query_type": "vector_semantic_hybrid", "top_k": 5})

    def test_endpoint_routes_all_traffic_to_the_version_with_a2a(self):
        body = definition.endpoint_config(resolved(), "7").as_dict()
        rule = body["version_selector"]["version_selection_rules"][0]
        self.assertEqual((rule["agent_version"], rule["traffic_percentage"]), ("7", 100))
        self.assertEqual(set(body["protocol_configuration"]), {"responses", "a2a"})

    def test_agent_card(self):
        card = definition.agent_card(resolved()).as_dict()
        self.assertEqual([s["id"] for s in card["skills"]], ["policy-lookup", "formulary-lookup"])


class FakeAgents:
    def __init__(self, existing=None):
        self.versions = list(existing or [])
        self.created, self.updated = [], []

    def list_versions(self, name, limit=None, order=None):
        return iter(reversed(self.versions))

    def create_version(self, name, definition, description, metadata):
        v = SimpleNamespace(version=str(len(self.versions) + 1), metadata=metadata)
        self.versions.append(v)
        self.created.append(v)
        return v

    def update_details(self, name, agent_endpoint, agent_card):
        self.updated.append(agent_endpoint)


@unittest.skipIf(sdk_models is None, "azure-ai-projects not installed")
class DeployTests(unittest.TestCase):
    def project(self, existing=None):
        return SimpleNamespace(
            agents=FakeAgents(existing),
            connections=SimpleNamespace(get=lambda name: SimpleNamespace(id=f"/connections/{name}")),
        )

    def test_first_deploy_creates_version_one(self):
        project = self.project()
        record = deploy(project, resolved(), "dev")
        self.assertEqual((record["agent_version"], record["created"]), ("1", True))
        self.assertEqual(len(project.agents.updated), 1)

    def test_unchanged_definition_reuses_the_latest_version(self):
        agent = resolved()
        project = self.project([SimpleNamespace(version="3", metadata={"definition_sha256": agent.fingerprint()})])
        record = deploy(project, agent, "dev")
        self.assertEqual((record["agent_version"], record["created"]), ("3", False))
        self.assertEqual(project.agents.created, [])

    def test_changed_or_forced_definition_creates_a_new_version(self):
        agent = resolved()
        project = self.project([SimpleNamespace(version="3", metadata={"definition_sha256": "old"})])
        self.assertEqual(deploy(project, agent, "dev")["agent_version"], "2")
        project = self.project([SimpleNamespace(version="3", metadata={"definition_sha256": agent.fingerprint()})])
        self.assertTrue(deploy(project, agent, "dev", force=True)["created"])


if __name__ == "__main__":
    unittest.main()
