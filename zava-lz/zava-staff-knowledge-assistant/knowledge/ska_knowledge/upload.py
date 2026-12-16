"""Synchronise the synthetic corpus with the document storage containers (ska ADR-0108).

Only changed documents are uploaded (content MD5 and metadata compared), so the indexer re-embeds — and
spends gateway tokens on — changed documents only. Documents removed from the repository are not deleted:
their blob gets `is_deleted=true`, which the data sources' soft-delete policy turns into index deletions.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .corpus import Document

CONTENT_TYPE = "text/markdown; charset=utf-8"


@dataclass
class SyncReport:
    uploaded: list[str] = field(default_factory=list)
    unchanged: list[str] = field(default_factory=list)
    marked_deleted: list[str] = field(default_factory=list)

    def summary(self) -> str:
        return f"{len(self.uploaded)} uploaded, {len(self.unchanged)} unchanged, {len(self.marked_deleted)} marked deleted"


def sync_corpus(service_client, documents: list[Document], containers: list[str], dry_run: bool = False) -> SyncReport:
    """Upload new or changed documents and soft-delete blobs that are no longer in the corpus.

    `service_client` is an azure.storage.blob.BlobServiceClient (or a test double with the same calls).
    """
    from azure.core.exceptions import ResourceNotFoundError
    from azure.storage.blob import ContentSettings

    report = SyncReport()
    unknown = sorted({d.container for d in documents} - set(containers))
    if unknown:
        raise ValueError(f"documents target containers the landing zone does not create: {', '.join(unknown)}")

    for container in containers:
        container_client = service_client.get_container_client(container)
        wanted = {d.blob_name: d for d in documents if d.container == container}

        for name, doc in sorted(wanted.items()):
            blob = container_client.get_blob_client(name)
            try:
                props = blob.get_blob_properties()
                current_md5 = bytes(props.content_settings.content_md5 or b"")
                same = current_md5 == doc.md5 and dict(props.metadata or {}) == doc.metadata
            except ResourceNotFoundError:
                same = False
            key = f"{container}/{name}"
            if same:
                report.unchanged.append(key)
                continue
            report.uploaded.append(key)
            if not dry_run:
                blob.upload_blob(
                    doc.content,
                    overwrite=True,
                    metadata=doc.metadata,
                    content_settings=ContentSettings(content_type=CONTENT_TYPE, content_md5=bytearray(doc.md5)),
                )

        for item in container_client.list_blobs(include=["metadata"]):
            metadata = dict(item.metadata or {})
            if item.name in wanted or metadata.get("is_deleted") == "true":
                continue
            report.marked_deleted.append(f"{container}/{item.name}")
            if not dry_run:
                container_client.get_blob_client(item.name).set_blob_metadata({**metadata, "is_deleted": "true"})
    return report
