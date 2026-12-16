"""Create or update the assistant's knowledge: corpus upload, AI Search definitions, indexer runs, smoke query.

    python -m ska_knowledge.deploy --environment dev --outputs infra-outputs.json [--dry-run DIR]

Steps (ska ADR-0108): 1 check the corpus → 2 upload changed documents → 3 PUT index, data sources,
skillset, indexers (Blob; SharePoint too when `sharepoint.enabled`) → 4 run the Blob indexers and wait →
5 smoke query (keyword count + a vector query, which exercises the gateway vectorizer).
The embeddings contract key is read from the environment variable named in settings (never logged).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from ska_common.auth import get_credential
from ska_common.settings import load_release_settings

from .corpus import load_corpus
from .render import Definition, blob_definitions, merged_settings, sharepoint_definitions
from .search_client import SearchClient, SearchError
from .upload import sync_corpus

KNOWLEDGE_DIR = Path(__file__).resolve().parent.parent


def build_definitions(settings: dict, release: dict, embeddings_key: str | None) -> list[Definition]:
    search_dir = KNOWLEDGE_DIR / "search"
    defs = blob_definitions(search_dir, settings, release, embeddings_key)
    if settings["sharepoint"]["enabled"]:
        defs += sharepoint_definitions(search_dir, settings, release, embeddings_key)
    return defs


def write_dry_run(defs: list[Definition], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for d in defs:
        (out_dir / f"{d.kind}-{d.name}.json").write_text(json.dumps(d.redacted(), indent=2) + "\n", encoding="utf-8")


def apply_definitions(client: SearchClient, defs: list[Definition], recreate_index: bool) -> None:
    for d in defs:
        if recreate_index and d.kind == "indexes":
            print(f"  delete index {d.name} (--recreate-index)")
            client.delete("indexes", d.name)
        status = client.put(d.kind, d.name, d.body)
        print(f"  {d.kind[:-1]:<10} {d.name:<40} {'created' if status == 201 else 'updated'}")


def run_indexers(client: SearchClient, names: list[str], started: datetime, timeout_minutes: int) -> list[str]:
    failures = []
    for name in names:
        client.run_indexer(name)
    for name in names:
        result = client.wait_for_indexer(name, started, timeout_minutes * 60)
        items, failed = result.get("itemsProcessed", 0), result.get("itemsFailed", 0)
        print(f"  indexer {name}: {result.get('status')} ({items} processed, {failed} failed)")
        if result.get("status") != "success" or failed:
            failures.append(f"{name}: {result.get('status')} {result.get('errorMessage') or ''}".strip())
            for err in (result.get("errors") or [])[:5]:
                print(f"    error: {err.get('key', '')} {err.get('errorMessage', '')}")
    return failures


def smoke_query(client: SearchClient, index: str, expected_chunks_at_least: int, smoke: dict) -> list[str]:
    problems = []
    counted = client.search(index, {"search": "*", "count": True, "top": 0})
    count = counted.get("@odata.count", 0)
    print(f"  {index}: {count} chunks")
    if count < expected_chunks_at_least:
        problems.append(f"{index} has {count} chunks, expected at least {expected_chunks_at_least}")
    if not smoke.get("vector", True):
        print("  vectorisation is off: no vector query")
        return problems
    hits = client.search(index, {
        "select": "doc_id,title",
        "top": 3,
        "vectorQueries": [{"kind": "text", "text": smoke["text"], "fields": "content_vector", "k": 3}],
    }).get("value", [])
    found = [h.get("doc_id") for h in hits]
    print(f"  vector query → {found}")
    if smoke["expect_doc_id"] not in found:
        problems.append(f"vector query did not return {smoke['expect_doc_id']} (got {found})")
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--environment", required=True, choices=["dev", "prod"])
    parser.add_argument("--outputs", required=True, help="terraform output -json of infra/ (release_settings)")
    parser.add_argument("--settings", default=str(KNOWLEDGE_DIR / "settings.json"))
    parser.add_argument("--dry-run", metavar="DIR", help="render definitions (keys redacted) into DIR; no Azure calls")
    parser.add_argument("--skip-upload", action="store_true")
    parser.add_argument("--skip-run", action="store_true", help="do not run indexers or the smoke query")
    parser.add_argument("--recreate-index", action="store_true", help="delete and recreate indexes (breaking schema change; dev)")
    args = parser.parse_args(argv)

    settings = merged_settings(json.loads(Path(args.settings).read_text(encoding="utf-8")), args.environment)
    release = load_release_settings(args.outputs, args.environment)
    if args.recreate_index and args.environment == "prod":
        parser.error("--recreate-index is not allowed in prod")

    print("1. corpus")
    docs = load_corpus(KNOWLEDGE_DIR / "documents")
    print(f"  {len(docs)} synthetic documents")

    key = os.environ.get(settings["embedding"]["api_key_env"]) or None
    if args.dry_run:
        key = key or "dry-run-placeholder"
    defs = build_definitions(settings, release, key)

    if args.dry_run:
        write_dry_run(defs, Path(args.dry_run))
        print(f"dry run: {len(defs)} definitions written to {args.dry_run}")
        return 0

    credential = get_credential()

    print("2. upload")
    if args.skip_upload:
        print("  skipped")
    else:
        from azure.storage.blob import BlobServiceClient

        service = BlobServiceClient(account_url=release["documents_blob_endpoint"], credential=credential)
        report = sync_corpus(service, docs, release["documents_containers"])
        print(f"  {report.summary()}")

    print("3. AI Search definitions")
    client = SearchClient(release["search_endpoint"], credential, settings["search_api_version"])
    started = datetime.now(timezone.utc)
    apply_definitions(client, defs, args.recreate_index)

    if args.skip_run:
        print("4-5. skipped")
        return 0

    print("4. indexers (Blob)")
    blob_indexers = [d.name for d in defs if d.kind == "indexers" and d.name.startswith(settings["blob"]["indexer_prefix"])]
    problems = run_indexers(client, blob_indexers, started, settings["indexer_timeout_minutes"])

    print("5. smoke query")
    smoke = {**settings["smoke_query"], "vector": settings["vectorisation"] == "gateway"}
    problems += smoke_query(client, settings["blob"]["index_name"], len(docs), smoke)

    if settings["sharepoint"]["enabled"]:
        print("  SharePoint indexers run on their own schedule; check them with GET indexers('<name>')/search.status.")

    if problems:
        for p in problems:
            print(f"##vso[task.logissue type=error]{p}")
        return 1
    print("knowledge deployed")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (SearchError, ValueError) as exc:
        print(f"##vso[task.logissue type=error]{exc}")
        sys.exit(1)
