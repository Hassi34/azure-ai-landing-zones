"""Render the AI Search definitions in knowledge/search/ (ska ADR-0107, ADR-0108, ADR-0109, ADR-0121).

Definitions are plain JSON files with `${NAME}` placeholders. A string that is exactly one placeholder takes
the value's own type (numbers, null); placeholders inside longer strings are substituted as text.
"""

from __future__ import annotations

import copy
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

PLACEHOLDER = re.compile(r"\$\{([A-Z0-9_]+)\}")
SECRET_PLACEHOLDERS = ("EMBEDDINGS_API_KEY",)
SECRET_HEADERS = ("api-key",)
REDACTED = "<redacted>"
# custom_web_api (ska ADR-0121): custom Web API skill + vectorizer → the gateway's search-embeddings adapter, with the
# contract key in the api-key header AND a token for the gateway app. api_key / managed_identity: the native Azure
# OpenAI skill and vectorizer, which send one of the two only (ska ADR-0107) — kept for a key-only or token-only contract.
NATIVE_AUTH_MODES = ("api_key", "managed_identity")
AUTH_MODES = ("custom_web_api",) + NATIVE_AUTH_MODES
VECTORISATION = ("gateway", "none")

# Order matters: an indexer needs its index, data source and skillset first.
KIND_ORDER = {"indexes": 0, "datasources": 1, "skillsets": 2, "indexers": 3}


class RenderError(ValueError):
    """Raised when a placeholder has no value or the settings are inconsistent."""


@dataclass(frozen=True)
class Definition:
    kind: str  # REST collection: indexes | datasources | skillsets | indexers
    name: str
    body: dict

    def redacted(self) -> dict:
        """The body with secrets masked, for logs and dry-run output."""
        return _redact(self.body)


def substitute(node: Any, values: dict[str, Any]) -> Any:
    """Replace placeholders recursively; raise on any placeholder without a value."""
    if isinstance(node, dict):
        return {k: substitute(v, values) for k, v in node.items()}
    if isinstance(node, list):
        return [substitute(v, values) for v in node]
    if isinstance(node, str):
        whole = PLACEHOLDER.fullmatch(node)
        if whole:
            return _value(whole.group(1), values)
        return PLACEHOLDER.sub(lambda m: str(_value(m.group(1), values)), node)
    return node


def _value(name: str, values: dict[str, Any]) -> Any:
    if name not in values:
        raise RenderError(f"no value for ${{{name}}}")
    return values[name]


def apply_auth_mode(body: dict, mode: str) -> dict:
    """api_key: keep apiKey, authIdentity null. managed_identity: drop apiKey so Search uses its system identity.

    Search sends either the key or a token for the Cognitive Services audience, never both, and the token's
    audience cannot be changed (ska ADR-0107).
    """
    if mode not in NATIVE_AUTH_MODES:
        raise RenderError(f"native embedding auth must be one of {NATIVE_AUTH_MODES}")
    body = copy.deepcopy(body)
    for params in _embedding_parameter_blocks(body):
        if mode == "managed_identity":
            params.pop("apiKey", None)
        params["authIdentity"] = None
    return body


def to_custom_web_api(body: dict, values: dict[str, Any], embedding: dict) -> dict:
    """embedding.auth = custom_web_api (ska ADR-0121): replace the native embedding skill and vectorizer with custom
    Web API ones that call the gateway's search-embeddings adapter.

    They are the only Search features that send a custom header (the contract key, api-key) and a managed-identity
    token for an audience we choose (authResourceId = the gateway app, so the token carries Model.Invoke) together.
    The adapter turns Search's values/recordId/data format into an embeddings call on the gateway's Azure OpenAI API,
    where the contract's key, token, PII, limits and usage checks run unchanged, and returns data.vector.
    """
    body = copy.deepcopy(body)
    headers = {"api-key": values["EMBEDDINGS_API_KEY"]}
    for i, skill in enumerate(body.get("skills", [])):
        if skill.get("@odata.type") != "#Microsoft.Skills.Text.AzureOpenAIEmbeddingSkill":
            continue
        body["skills"][i] = {
            "@odata.type": "#Microsoft.Skills.Custom.WebApiSkill",
            "name": skill["name"],
            "description": "Contract key (api-key header) + token for the gateway app, through the gateway's search-embeddings adapter (ska ADR-0121).",
            "context": skill["context"],
            "uri": values["EMBEDDINGS_ADAPTER_URL"],
            "httpMethod": "POST",
            "httpHeaders": dict(headers),
            "authResourceId": values["AI_GATEWAY_AUDIENCE"],
            "authIdentity": None,
            "timeout": "PT60S",
            "batchSize": int(embedding["batch_size"]),
            "degreeOfParallelism": int(embedding["degree_of_parallelism"]),
            "inputs": skill["inputs"],
            "outputs": [{"name": "vector", "targetName": o["targetName"]} for o in skill["outputs"]],
        }
    for vectorizer in body.get("vectorSearch", {}).get("vectorizers", []):
        if vectorizer.get("kind") != "azureOpenAI":
            continue
        vectorizer.pop("azureOpenAIParameters", None)
        vectorizer["kind"] = "customWebApi"
        vectorizer["customWebApiParameters"] = {
            "uri": values["EMBEDDINGS_ADAPTER_URL"],
            "httpMethod": "POST",
            "httpHeaders": dict(headers),
            "authResourceId": values["AI_GATEWAY_AUDIENCE"],
            "authIdentity": None,
            "timeout": "PT30S",
        }
    return body


def without_vectors(body: dict) -> dict:
    """vectorisation = none: drop the vector field, vector search, the embedding skill and its mapping.

    The fallback when AI Search cannot reach the gateway (ska ADR-0107): keyword search with the semantic
    ranker, no gateway calls from Search at indexing or query time.
    """
    body = copy.deepcopy(body)
    if "fields" in body:
        body["fields"] = [f for f in body["fields"] if f["name"] != "content_vector"]
        body.pop("vectorSearch", None)
    if "skills" in body:
        body["skills"] = [s for s in body["skills"] if not s.get("@odata.type", "").endswith("AzureOpenAIEmbeddingSkill")]
        for selector in body.get("indexProjections", {}).get("selectors", []):
            selector["mappings"] = [m for m in selector["mappings"] if m["name"] != "content_vector"]
    return body


def _shape(body: dict, settings: dict, values: dict[str, Any], source: str) -> dict:
    """Apply the vectorisation and embedding-auth settings to an index or skillset body (source: blob | sharepoint)."""
    if settings["vectorisation"] not in VECTORISATION:
        raise RenderError(f"vectorisation must be one of {VECTORISATION}")
    if settings["vectorisation"] == "none":
        return without_vectors(body)
    mode = settings["embedding"]["auth"]
    if mode not in AUTH_MODES:
        raise RenderError(f"embedding auth must be one of {AUTH_MODES}")
    if mode == "custom_web_api":
        if source == "sharepoint":
            # Custom Web API skills aren't supported with SharePoint ACL ingestion (ska ADR-0121): the permission-
            # trimmed index stays keyword + semantic.
            return without_vectors(body)
        return to_custom_web_api(body, values, settings["embedding"])
    return apply_auth_mode(body, mode)


def _embedding_parameter_blocks(body: dict):
    for skill in body.get("skills", []):
        if skill.get("@odata.type") == "#Microsoft.Skills.Text.AzureOpenAIEmbeddingSkill":
            yield skill
    for vectorizer in body.get("vectorSearch", {}).get("vectorizers", []):
        if vectorizer.get("kind") == "azureOpenAI":
            yield vectorizer["azureOpenAIParameters"]


def _redact(node: Any) -> Any:
    if isinstance(node, dict):
        out = {}
        for k, v in node.items():
            if k == "apiKey" and v:
                out[k] = REDACTED
            elif k == "httpHeaders" and isinstance(v, dict):
                out[k] = {h: (REDACTED if h.lower() in SECRET_HEADERS and hv else hv) for h, hv in v.items()}
            else:
                out[k] = _redact(v)
        return out
    if isinstance(node, list):
        return [_redact(v) for v in node]
    return node


def load_template(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def merged_settings(settings: dict, environment: str) -> dict:
    """Defaults with the environment's overrides (one level deep)."""
    merged = {k: copy.deepcopy(v) for k, v in settings.items() if k not in ("environments", "$comment")}
    for key, value in settings.get("environments", {}).get(environment, {}).items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = {**merged[key], **value}
        else:
            merged[key] = value
    return merged


def common_values(settings: dict, release: dict, embeddings_key: str | None) -> dict[str, Any]:
    embedding = settings["embedding"]
    vectors = settings["vectorisation"] == "gateway"
    if vectors and embedding["auth"] in ("api_key", "custom_web_api") and not embeddings_key:
        raise RenderError(
            f"embedding.auth is {embedding['auth']} but {embedding['api_key_env']} is empty: the ska-search-embeddings "
            "contract key must come from the pipeline (gateway Key Vault secret SKA-SEARCH-EMBEDDINGS-KEY)."
        )
    audience = release.get("ai_gateway_audience") or ""
    if vectors and embedding["auth"] == "custom_web_api" and not audience:
        raise RenderError(
            "embedding.auth is custom_web_api but release_settings lacks ai_gateway_audience "
            "(api://<client id of app-aigw-<env>>): Search's token must be for the gateway app (ska ADR-0121)."
        )
    endpoint = release["ai_gateway_endpoint"].rstrip("/")
    adapter_url = (
        f"{endpoint}/{embedding.get('adapter_path', 'search-embeddings').strip('/')}/deployments/{embedding['deployment']}"
        f"/embeddings?api-version={embedding.get('api_version', '2024-10-21')}&dimensions={int(embedding['dimensions'])}"
    )
    return {
        "AI_GATEWAY_ENDPOINT": endpoint,
        "AI_GATEWAY_AUDIENCE": audience,
        "EMBEDDINGS_ADAPTER_URL": adapter_url,
        "EMBEDDING_DEPLOYMENT": embedding["deployment"],
        "EMBEDDING_MODEL": embedding["model"],
        "EMBEDDING_DIMENSIONS": int(embedding["dimensions"]),
        "EMBEDDINGS_API_KEY": embeddings_key or "",
        "CHUNK_SIZE": int(settings["chunking"]["size"]),
        "CHUNK_OVERLAP": int(settings["chunking"]["overlap"]),
    }


def blob_definitions(search_dir: Path, settings: dict, release: dict, embeddings_key: str | None) -> list[Definition]:
    """Index, one data source + indexer per container, and the shared skillset for the Blob corpus."""
    blob = settings["blob"]
    values = {
        **common_values(settings, release, embeddings_key),
        "INDEX_NAME": blob["index_name"],
        "SKILLSET_NAME": blob["skillset_name"],
        "DOCUMENTS_STORAGE_ID": release["documents_storage_id"],
    }
    defs = [
        Definition("indexes", blob["index_name"], _shape(substitute(load_template(search_dir / "blob/index.json"), values), settings, values, "blob")),
        Definition("skillsets", blob["skillset_name"], _shape(substitute(load_template(search_dir / "blob/skillset.json"), values), settings, values, "blob")),
    ]
    for container in release["documents_containers"]:
        per = {
            **values,
            "CONTAINER": container,
            "DATASOURCE_NAME": f"{blob['datasource_prefix']}{container}",
            "INDEXER_NAME": f"{blob['indexer_prefix']}{container}-indexer",
        }
        defs.append(Definition("datasources", per["DATASOURCE_NAME"], substitute(load_template(search_dir / "blob/datasource.json"), per)))
        defs.append(Definition("indexers", per["INDEXER_NAME"], substitute(load_template(search_dir / "blob/indexer.json"), per)))
    return _ordered(defs)


def sharepoint_definitions(search_dir: Path, settings: dict, release: dict, embeddings_key: str | None) -> list[Definition]:
    """SharePoint Online with permissions (preview; off unless sharepoint.enabled). See ska ADR-0109."""
    spo = settings["sharepoint"]
    unresolved = [k for k in ("tenant_id", "app_client_id", "search_identity_app_id") if str(spo.get(k, "")).startswith("<") or not spo.get(k)]
    unresolved += [s["key"] for s in spo.get("sites", []) if "<" in s["url"]]
    if unresolved:
        raise RenderError(
            "sharepoint.enabled needs the platform's indexer app registration and real site URLs; still placeholders: "
            + ", ".join(unresolved)
        )
    values = {
        **common_values(settings, release, embeddings_key),
        "INDEX_NAME": spo["index_name"],
        "SKILLSET_NAME": spo["skillset_name"],
        "TENANT_ID": spo["tenant_id"],
        "SHAREPOINT_APP_CLIENT_ID": spo["app_client_id"],
        "SEARCH_IDENTITY_APP_ID": spo["search_identity_app_id"],
    }
    defs = [
        Definition("indexes", spo["index_name"], _shape(substitute(load_template(search_dir / "sharepoint/index.json"), values), settings, values, "sharepoint")),
        Definition("skillsets", spo["skillset_name"], _shape(substitute(load_template(search_dir / "sharepoint/skillset.json"), values), settings, values, "sharepoint")),
    ]
    for site in spo["sites"]:
        per = {
            **values,
            "SITE_URL": site["url"],
            "DATASOURCE_NAME": f"{spo['datasource_prefix']}{site['key']}",
            "INDEXER_NAME": f"{spo['indexer_prefix']}{site['key']}-indexer",
        }
        defs.append(Definition("datasources", per["DATASOURCE_NAME"], substitute(load_template(search_dir / "sharepoint/datasource.json"), per)))
        defs.append(Definition("indexers", per["INDEXER_NAME"], substitute(load_template(search_dir / "sharepoint/indexer.json"), per)))
    return _ordered(defs)


def _ordered(defs: list[Definition]) -> list[Definition]:
    return sorted(defs, key=lambda d: (KIND_ORDER[d.kind], d.name))
