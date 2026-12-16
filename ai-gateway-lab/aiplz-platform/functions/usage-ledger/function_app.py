"""Usage ledger function (ADR-051): usage events from the aiplz-usage event hub into AiplzUsage_CL.

Flex Consumption, Python v2 programming model. The Event Hubs trigger reads with the function's user-assigned
identity (UsageEventHub__fullyQualifiedNamespace, __credential, __clientId: modules/usage-pipeline) from its own
consumer group; each batch becomes rows (usage_ledger.parse) that go to the Logs Ingestion API through the DCR, with
the same identity (Monitoring Metrics Publisher on the DCR). A failed upload raises, so host.json's retry policy
runs the batch again; events stay in the event hub for 7 days. The logs hold counts, never an event's values.
verify on the first deployment: the decorator's consumer_group and cardinality arguments, and the batch reaching the
table within minutes (T13).
"""

from __future__ import annotations

import logging
import os

import azure.functions as func
from azure.identity import ManagedIdentityCredential
from azure.monitor.ingestion import LogsIngestionClient

import usage_ledger

app = func.FunctionApp()
COLUMNS = usage_ledger.load_columns()
_client: LogsIngestionClient | None = None


def ingestion_client() -> LogsIngestionClient:
    """One client per worker, signed in as the function's user-assigned identity."""
    global _client
    if _client is None:
        credential = ManagedIdentityCredential(client_id=os.environ["AZURE_CLIENT_ID"])
        _client = LogsIngestionClient(endpoint=os.environ["USAGE_LOGS_INGESTION_ENDPOINT"], credential=credential)
    return _client


@app.event_hub_message_trigger(
    arg_name="events",
    event_hub_name="%USAGE_EVENT_HUB%",
    connection="UsageEventHub",
    consumer_group="%USAGE_CONSUMER_GROUP%",
    cardinality=func.Cardinality.MANY,
)
def usage_ledger_ingest(events: list[func.EventHubEvent]) -> None:
    batch = usage_ledger.parse((event.get_body() for event in events), COLUMNS)
    if batch.rows:
        ingestion_client().upload(
            rule_id=os.environ["USAGE_DCR_IMMUTABLE_ID"],
            stream_name=os.environ["USAGE_STREAM"],
            logs=batch.rows,
        )
    logging.info(
        "usage ledger: %d events, %d rows written, %d rejected, %d fields replaced, %d fields dropped",
        len(events),
        len(batch.rows),
        batch.rejected,
        batch.replaced,
        batch.dropped,
    )
    if batch.rejected or batch.replaced or batch.dropped:
        logging.warning("usage ledger: events that do not follow usage_schema.json (counts above)")
