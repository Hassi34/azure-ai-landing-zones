"""Unit tests for knowledge/ (no Azure access). Run: python -m unittest discover -s knowledge/tests"""

from __future__ import annotations

import json
import re
import tempfile
import unittest
from collections import namedtuple
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

from ska_knowledge import render
from ska_knowledge.corpus import CorpusError, load_corpus, load_document
from ska_knowledge.deploy import KNOWLEDGE_DIR, build_definitions, main
from ska_knowledge.search_client import SearchClient
from ska_knowledge.upload import sync_corpus

RELEASE = {
    "environment": "dev",
    "foundry_project_endpoint": "https://aif-ska-dev-eus2-1a2b.services.ai.azure.com/api/projects/proj-ska-assistant-dev-eus2-001",
    "foundry_project_name": "proj-ska-assistant-dev-eus2-001",
    "model_prefix": "ai-gateway/",
    "search_name": "srch-ska-dev-eus2-1a2b",
    "search_endpoint": "https://srch-ska-dev-eus2-1a2b.search.windows.net",
    "search_connection_name": "srch-ska-dev-eus2-1a2b",
    "documents_storage_name": "stskadocsdeveus21a2b",
    "documents_blob_endpoint": "https://stskadocsdeveus21a2b.blob.core.windows.net/",
    "documents_storage_id": "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-ska-dev-eus2-001/providers/Microsoft.Storage/storageAccounts/stskadocsdeveus21a2b",
    "documents_containers": ["policies", "sops", "formulary"],
    "ai_gateway_endpoint": "https://apim-aigw-dev-eus2-3c4d.azure-api.net",
    "ai_gateway_audience": "api://11111111-2222-3333-4444-555555555555",
}
KEY = "test-embeddings-key-not-a-secret"
ADAPTER = "https://apim-aigw-dev-eus2-3c4d.azure-api.net/search-embeddings/deployments/text-embedding-3-small/embeddings?api-version=2024-10-21&dimensions=1536"


def settings(environment: str = "dev", vectorisation: str | None = "gateway") -> dict:
    """Committed settings, with the vectorisation mode under test made explicit (the committed default can
    change, ska ADR-0120). vectorisation=None keeps the committed value."""
    s = render.merged_settings(json.loads((KNOWLEDGE_DIR / "settings.json").read_text()), environment)
    if vectorisation is not None:
        s["vectorisation"] = vectorisation
    return s


class CorpusTests(unittest.TestCase):
    def setUp(self):
        self.docs = load_corpus(KNOWLEDGE_DIR / "documents")

    def test_about_twenty_documents_in_three_containers(self):
        self.assertEqual(len(self.docs), 20)
        by_container = {c: sum(d.container == c for d in self.docs) for c in ("policies", "sops", "formulary")}
        self.assertEqual(by_container, {"policies": 8, "sops": 7, "formulary": 5})

    def test_every_document_is_marked_synthetic_and_fictional(self):
        for d in self.docs:
            self.assertIn("SYNTHETIC DOCUMENT.", d.body[:400], d.path.name)
            self.assertIn("Zava General Hospital is not a real", d.body, d.path.name)

    def test_no_contact_details_that_could_be_real(self):
        email = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
        phone = re.compile(r"\(?\b\d{3}\)?[-. ]\d{3}[-. ]\d{4}\b")
        for d in self.docs:
            self.assertIsNone(email.search(d.body), f"{d.path.name}: e-mail address")
            self.assertIsNone(phone.search(d.body), f"{d.path.name}: phone number")
            for m in re.finditer(r"\b4-\d{4}\b", d.body):
                self.assertIn("fictional", d.body[m.end(): m.end() + 40], f"{d.path.name}: extension {m.group()} not marked fictional")

    def test_formulary_gives_no_doses(self):
        dose = re.compile(r"\b\d+(\.\d+)?\s?(mg|mcg|g|units?|mL/h|mg/kg)\b", re.IGNORECASE)
        for d in self.docs:
            if d.container == "formulary":
                self.assertIsNone(dose.search(d.body), f"{d.path.name}: looks like a dose")

    def test_metadata_is_blob_safe(self):
        for d in self.docs:
            self.assertEqual(set(d.metadata), {"doc_id", "title", "category", "department", "version", "effective_date", "audience", "is_deleted"})
            for k, v in d.metadata.items():
                v.encode("ascii")
                self.assertTrue(re.fullmatch(r"[a-z_]+", k))
            self.assertTrue(d.metadata["title"].startswith(f"{d.doc_id}: "))

    def test_rules_are_enforced(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "pol-099-bad.md"
            bad.write_text("---\ndoc_id: POL-099\ntitle: Bad\ncategory: sop\ndepartment: X\nowner_role: Y\nversion: '1'\n"
                           "effective_date: 2026-01-01\naudience: all-staff\n---\n> SYNTHETIC DOCUMENT.\n", encoding="utf-8")
            with self.assertRaisesRegex(CorpusError, "category must be 'policy'"):
                load_document(bad)
            bad.write_text("---\ndoc_id: POL-099\ntitle: Bad\ncategory: policy\ndepartment: X\nowner_role: Y\nversion: '1'\n"
                           "effective_date: 2026-01-01\naudience: all-staff\n---\nNo banner\n", encoding="utf-8")
            with self.assertRaisesRegex(CorpusError, "synthetic-content banner"):
                load_document(bad)


class RenderTests(unittest.TestCase):
    def test_blob_definitions_are_complete_and_ordered(self):
        defs = build_definitions(settings(), RELEASE, KEY)
        self.assertEqual([d.kind for d in defs], ["indexes", "datasources", "datasources", "datasources", "skillsets", "indexers", "indexers", "indexers"])
        self.assertEqual({d.name for d in defs if d.kind == "indexers"}, {"ska-blob-policies-indexer", "ska-blob-sops-indexer", "ska-blob-formulary-indexer"})
        for d in defs:
            self.assertNotIn("${", json.dumps(d.body), d.name)

    def test_custom_web_api_sends_contract_key_and_gateway_token(self):
        """ska ADR-0121: the only Search features that send the key header and a token for the gateway app together."""
        defs = {d.name: d for d in build_definitions(settings(), RELEASE, KEY)}
        index, skillset = defs["ska-knowledge"].body, defs["ska-knowledge-skillset"].body
        vectorizer = index["vectorSearch"]["vectorizers"][0]
        self.assertEqual(vectorizer["kind"], "customWebApi")
        self.assertNotIn("azureOpenAIParameters", vectorizer)
        skill = next(sk for sk in skillset["skills"] if sk["name"] == "embed-chunks-through-gateway")
        self.assertEqual(skill["@odata.type"], "#Microsoft.Skills.Custom.WebApiSkill")
        self.assertFalse(any(sk["@odata.type"].endswith("AzureOpenAIEmbeddingSkill") for sk in skillset["skills"]))
        for params in (vectorizer["customWebApiParameters"], skill):
            self.assertEqual(params["uri"], ADAPTER)
            self.assertEqual(params["httpMethod"], "POST")
            self.assertEqual(params["httpHeaders"], {"api-key": KEY})
            self.assertEqual(params["authResourceId"], RELEASE["ai_gateway_audience"])
            self.assertIsNone(params["authIdentity"])
        self.assertEqual(skill["outputs"], [{"name": "vector", "targetName": "content_vector"}])
        self.assertEqual((skill["batchSize"], skill["degreeOfParallelism"]), (16, 2))
        self.assertEqual(next(f for f in index["fields"] if f["name"] == "content_vector")["dimensions"], 1536)
        for name in ("ska-knowledge", "ska-knowledge-skillset"):
            redacted = json.dumps(defs[name].redacted())
            self.assertNotIn(KEY, redacted)
            self.assertIn("<redacted>", redacted)

    def test_custom_web_api_needs_the_gateway_audience(self):
        release = {k: v for k, v in RELEASE.items() if k != "ai_gateway_audience"}
        with self.assertRaisesRegex(render.RenderError, "ai_gateway_audience"):
            build_definitions(settings(), release, KEY)
        s = settings(vectorisation="none")  # no Search → gateway calls: no audience needed
        self.assertTrue(build_definitions(s, release, None))

    def test_gateway_vectorisation_uses_contract_key(self):
        s = settings()
        s["embedding"]["auth"] = "api_key"  # native skill: key only (a key-only contract, ska ADR-0107)
        defs = {d.name: d for d in build_definitions(s, RELEASE, KEY)}
        index, skillset = defs["ska-knowledge"].body, defs["ska-knowledge-skillset"].body
        vec = index["vectorSearch"]["vectorizers"][0]["azureOpenAIParameters"]
        emb = next(s for s in skillset["skills"] if s["@odata.type"].endswith("AzureOpenAIEmbeddingSkill"))
        for params in (vec, emb):
            self.assertEqual(params["resourceUri"], "https://apim-aigw-dev-eus2-3c4d.azure-api.net")
            self.assertEqual(params["deploymentId"], "text-embedding-3-small")
            self.assertEqual(params["apiKey"], KEY)
            self.assertIsNone(params["authIdentity"])
        self.assertEqual(emb["dimensions"], 1536)
        self.assertEqual(next(f for f in index["fields"] if f["name"] == "content_vector")["dimensions"], 1536)
        self.assertEqual(skillset["skills"][0]["maximumPageLength"], 2000)
        self.assertNotIn(KEY, json.dumps(defs["ska-knowledge-skillset"].redacted()))

    def test_managed_identity_mode_sends_no_key(self):
        s = settings()
        s["embedding"]["auth"] = "managed_identity"
        defs = {d.name: d for d in build_definitions(s, RELEASE, None)}
        self.assertNotIn("apiKey", defs["ska-knowledge"].body["vectorSearch"]["vectorizers"][0]["azureOpenAIParameters"])
        self.assertNotIn("apiKey", json.dumps(defs["ska-knowledge-skillset"].body))

    def test_fallback_without_vectorisation_calls_no_gateway(self):
        s = settings()
        s["vectorisation"] = "none"
        defs = {d.name: d for d in build_definitions(s, RELEASE, None)}
        index, skillset = defs["ska-knowledge"].body, defs["ska-knowledge-skillset"].body
        self.assertNotIn("vectorSearch", index)
        self.assertNotIn("content_vector", [f["name"] for f in index["fields"]])
        self.assertEqual([sk["name"] for sk in skillset["skills"]], ["split-into-chunks"])
        self.assertNotIn("azure-api.net", json.dumps(index) + json.dumps(skillset))
        self.assertNotIn("content_vector", json.dumps(skillset["indexProjections"]))

    def test_missing_key_is_an_error_when_the_key_is_sent(self):
        for mode in ("custom_web_api", "api_key"):
            s = settings()
            s["embedding"]["auth"] = mode
            with self.assertRaisesRegex(render.RenderError, "SKA_SEARCH_EMBEDDINGS_KEY"):
                build_definitions(s, RELEASE, None)

    def test_blob_data_sources_use_managed_identity_and_soft_delete(self):
        ds = next(d for d in build_definitions(settings(), RELEASE, KEY) if d.name == "ska-blob-sops")
        self.assertEqual(ds.body["credentials"]["connectionString"], f"ResourceId={RELEASE['documents_storage_id']};")
        self.assertEqual(ds.body["container"]["name"], "sops")
        self.assertEqual(ds.body["dataDeletionDetectionPolicy"]["softDeleteColumnName"], "is_deleted")

    def test_sharepoint_is_off_by_default_and_refuses_placeholders(self):
        s = settings()
        self.assertFalse(s["sharepoint"]["enabled"])
        self.assertFalse(any(d.name.startswith("ska-spo") for d in build_definitions(s, RELEASE, KEY)))
        s["sharepoint"]["enabled"] = True
        with self.assertRaisesRegex(render.RenderError, "app_client_id"):
            build_definitions(s, RELEASE, KEY)

    def test_sharepoint_definitions_carry_permissions(self):
        s = settings()
        s["sharepoint"].update(
            enabled=True,
            tenant_id="00000000-0000-0000-0000-00000000aaaa",
            app_client_id="00000000-0000-0000-0000-00000000bbbb",
            search_identity_app_id="00000000-0000-0000-0000-00000000cccc",
            sites=[{"key": "allstaff", "url": "https://contoso.sharepoint.com/sites/ska-all-staff"}],
        )
        defs = {d.name: d for d in build_definitions(s, RELEASE, KEY)}
        index, ds = defs["ska-sharepoint"].body, defs["ska-spo-allstaff"].body
        self.assertEqual(index["permissionFilterOption"], "enabled")
        self.assertEqual({f["name"]: f.get("permissionFilter") for f in index["fields"] if f.get("permissionFilter")}, {"UserIds": "userIds", "GroupIds": "groupIds"})
        self.assertEqual(ds["type"], "sharepoint")
        self.assertEqual(ds["indexerPermissionOptions"], ["userIds", "groupIds"])
        cs = ds["credentials"]["connectionString"]
        self.assertIn("FederatedCredentialApplicationId=00000000-0000-0000-0000-00000000cccc", cs)
        self.assertNotIn("ApplicationSecret", cs)
        mappings = {m["name"]: m["source"] for m in defs["ska-sharepoint-skillset"].body["indexProjections"]["selectors"][0]["mappings"]}
        self.assertEqual(mappings["UserIds"], "/document/metadata_user_ids")
        self.assertEqual(mappings["GroupIds"], "/document/metadata_group_ids")
        # Custom Web API skills aren't supported with SharePoint ACL ingestion (ska ADR-0121): keyword + semantic here,
        # while the Blob index gets vectors through the adapter.
        self.assertNotIn("vectorSearch", index)
        self.assertNotIn("WebApiSkill", json.dumps(defs["ska-sharepoint-skillset"].body))
        self.assertIn("vectorSearch", defs["ska-knowledge"].body)

    def test_every_definition_file_is_valid_json(self):
        for path in (KNOWLEDGE_DIR / "search").rglob("*.json"):
            json.loads(path.read_text(encoding="utf-8"))


Token = namedtuple("Token", "token expires_on")


class FakeCredential:
    def get_token(self, *scopes):
        self.scopes = scopes
        return Token("fake-token", 0)


class FakeResponse:
    def __init__(self, status: int, body: dict | None = None):
        self.status_code, self._body, self.text = status, body or {}, json.dumps(body or {})

    def json(self):
        return self._body


class FakeSession:
    def __init__(self, responses):
        self.responses, self.calls = list(responses), []

    def request(self, method, url, json=None, headers=None, timeout=None):
        self.calls.append((method, url, json, headers))
        return self.responses.pop(0)


class SearchClientTests(unittest.TestCase):
    def test_put_uses_entra_token_and_api_version(self):
        session = FakeSession([FakeResponse(201)])
        client = SearchClient("https://srch.search.windows.net/", FakeCredential(), "2026-08-01-preview", session=session)
        self.assertEqual(client.put("indexes", "ska-knowledge", {"name": "ska-knowledge"}), 201)
        method, url, body, headers = session.calls[0]
        self.assertEqual((method, url), ("PUT", "https://srch.search.windows.net/indexes('ska-knowledge')?api-version=2026-08-01-preview"))
        self.assertEqual(headers["Authorization"], "Bearer fake-token")
        self.assertNotIn("api-key", {h.lower() for h in headers})

    def test_errors_carry_the_service_message(self):
        client = SearchClient("https://srch.search.windows.net", FakeCredential(), "v", session=FakeSession([FakeResponse(400, {"error": {"code": "InvalidRequest", "message": "bad field"}})]))
        with self.assertRaisesRegex(Exception, "400: InvalidRequest bad field"):
            client.put("indexes", "x", {})

    def test_wait_for_indexer_ignores_older_runs(self):
        started = datetime.now(timezone.utc)
        old = (started - timedelta(hours=1)).isoformat()
        new = (started + timedelta(seconds=3)).isoformat()
        session = FakeSession([
            FakeResponse(200, {"lastResult": {"status": "success", "startTime": old}}),
            FakeResponse(200, {"lastResult": {"status": "inProgress", "startTime": new}}),
            FakeResponse(200, {"lastResult": {"status": "success", "startTime": new, "itemsProcessed": 8}}),
        ])
        client = SearchClient("https://s", FakeCredential(), "v", session=session, sleep=lambda s: None)
        self.assertEqual(client.wait_for_indexer("ix", started, timeout_s=60)["itemsProcessed"], 8)

    def test_user_token_goes_to_query_source_header(self):
        session = FakeSession([FakeResponse(200, {"value": []})])
        SearchClient("https://s", FakeCredential(), "v", session=session).search("ska-sharepoint", {"search": "x"}, user_token="user-token")
        self.assertEqual(session.calls[0][3]["x-ms-query-source-authorization"], "user-token")


class FakeBlob:
    def __init__(self, store, container, name):
        self.store, self.key = store, (container, name)

    def get_blob_properties(self):
        from azure.core.exceptions import ResourceNotFoundError

        if self.key not in self.store:
            raise ResourceNotFoundError("missing")
        md5, meta = self.store[self.key]
        return SimpleNamespace(content_settings=SimpleNamespace(content_md5=md5), metadata=meta)

    def upload_blob(self, data, overwrite, metadata, content_settings):
        self.store[self.key] = (bytes(content_settings.content_md5), dict(metadata))

    def set_blob_metadata(self, metadata):
        self.store[self.key] = (self.store[self.key][0], dict(metadata))


class FakeContainer:
    def __init__(self, store, name):
        self.store, self.name = store, name

    def get_blob_client(self, blob):
        return FakeBlob(self.store, self.name, blob)

    def list_blobs(self, include=None):
        return [SimpleNamespace(name=n, metadata=m) for (c, n), (_, m) in list(self.store.items()) if c == self.name]


class FakeService:
    def __init__(self):
        self.store = {}

    def get_container_client(self, name):
        return FakeContainer(self.store, name)


class UploadTests(unittest.TestCase):
    def test_sync_uploads_changes_only_and_soft_deletes_removed_documents(self):
        docs = load_corpus(KNOWLEDGE_DIR / "documents")
        service = FakeService()
        service.store[("policies", "pol-999-retired.md")] = (b"x", {"doc_id": "POL-999", "is_deleted": "false"})
        first = sync_corpus(service, docs, RELEASE["documents_containers"])
        self.assertEqual((len(first.uploaded), first.marked_deleted), (20, ["policies/pol-999-retired.md"]))
        second = sync_corpus(service, docs, RELEASE["documents_containers"])
        self.assertEqual((len(second.uploaded), len(second.unchanged), second.marked_deleted), (0, 20, []))
        self.assertEqual(service.store[("policies", "pol-999-retired.md")][1]["is_deleted"], "true")

    def test_unknown_container_is_rejected(self):
        docs = load_corpus(KNOWLEDGE_DIR / "documents")
        with self.assertRaisesRegex(ValueError, "formulary"):
            sync_corpus(FakeService(), docs, ["policies", "sops"])


class DryRunTests(unittest.TestCase):
    def test_dry_run_writes_redacted_definitions(self):
        with tempfile.TemporaryDirectory() as tmp:
            outputs = Path(tmp) / "outputs.json"
            outputs.write_text(json.dumps({"release_settings": {"value": RELEASE, "sensitive": False, "type": "object"}}))
            out = Path(tmp) / "rendered"
            self.assertEqual(main(["--environment", "dev", "--outputs", str(outputs), "--dry-run", str(out)]), 0)
            files = sorted(p.name for p in out.iterdir())
            self.assertIn("indexes-ska-knowledge.json", files)
            self.assertEqual(len(files), 8)
            skillset = (out / "skillsets-ska-knowledge-skillset.json").read_text()
            if settings(vectorisation=None)["vectorisation"] == "gateway":
                self.assertIn("<redacted>", skillset)
            else:  # vectorisation off (ska ADR-0120): no key and no gateway call to redact
                self.assertNotIn("azure-api.net", skillset)

    def test_outputs_of_another_environment_are_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            outputs = Path(tmp) / "outputs.json"
            outputs.write_text(json.dumps(RELEASE))
            with self.assertRaisesRegex(ValueError, "not 'prod'"):
                main(["--environment", "prod", "--outputs", str(outputs), "--dry-run", tmp])


if __name__ == "__main__":
    unittest.main()
