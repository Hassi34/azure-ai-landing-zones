"""Minimal AI Search REST client (ska ADR-0108).

REST rather than the azure-search-documents SDK: the definitions are reviewed JSON files, and the features
used here (APIM endpoints for the embedding skill and vectorizer, SharePoint permissions) are only in the
preview API, which the SDK does not always expose. Entra ID only (local auth is off on the service).
"""

from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone
from typing import Any, Callable

import requests

SCOPE = "https://search.azure.com/.default"
FINAL_STATES = ("success", "transientFailure", "persistentFailure", "reset")


class SearchError(RuntimeError):
    """A Search REST call failed."""


class SearchClient:
    def __init__(self, endpoint: str, credential, api_version: str, session: requests.Session | None = None,
                 sleep: Callable[[float], None] = time.sleep, timeout: float = 60.0):
        self.endpoint = endpoint.rstrip("/")
        self.credential = credential
        self.api_version = api_version
        self.session = session or requests.Session()
        self.sleep = sleep
        self.timeout = timeout

    # -- plumbing ---------------------------------------------------------------------------------------

    def _headers(self, extra: dict[str, str] | None = None) -> dict[str, str]:
        token = self.credential.get_token(SCOPE).token
        headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
        headers.update(extra or {})
        return headers

    def _call(self, method: str, path: str, body: Any = None, ok: tuple[int, ...] = (200, 201, 204),
              headers: dict[str, str] | None = None) -> requests.Response:
        url = f"{self.endpoint}/{path}?api-version={self.api_version}"
        response = self.session.request(method, url, json=body, headers=self._headers(headers), timeout=self.timeout)
        if response.status_code not in ok:
            raise SearchError(f"{method} {path} → {response.status_code}: {_error_text(response)}")
        return response

    # -- definitions ------------------------------------------------------------------------------------

    def put(self, kind: str, name: str, body: dict) -> int:
        """Create or update a definition; returns the HTTP status (201 created, 200/204 updated)."""
        return self._call("PUT", f"{kind}('{name}')", body, headers={"Prefer": "return=minimal"}).status_code

    def get(self, kind: str, name: str) -> dict | None:
        response = self._call("GET", f"{kind}('{name}')", ok=(200, 404))
        return None if response.status_code == 404 else response.json()

    def delete(self, kind: str, name: str) -> None:
        self._call("DELETE", f"{kind}('{name}')", ok=(204, 404))

    # -- indexers ---------------------------------------------------------------------------------------

    def run_indexer(self, name: str) -> bool:
        """Start a run. False when one is already in progress (a new indexer runs once on creation)."""
        return self._call("POST", f"indexers('{name}')/search.run", ok=(202, 204, 409)).status_code != 409

    def indexer_status(self, name: str) -> dict:
        return self._call("GET", f"indexers('{name}')/search.status").json()

    def wait_for_indexer(self, name: str, started: datetime, timeout_s: float, poll_s: float = 15.0) -> dict:
        """Poll until a run that started at or after `started` (less 5 s of clock skew) finishes; return it."""
        deadline = time.monotonic() + timeout_s
        not_before = started - timedelta(seconds=5)
        while True:
            status = self.indexer_status(name)
            last = status.get("lastResult") or {}
            if last.get("status") in FINAL_STATES and _parse_time(last.get("startTime")) >= not_before:
                return last
            if time.monotonic() >= deadline:
                raise SearchError(f"indexer {name} did not finish within {int(timeout_s)} s (last status {last.get('status')!r})")
            self.sleep(poll_s)

    # -- queries ----------------------------------------------------------------------------------------

    def search(self, index: str, body: dict, user_token: str | None = None) -> dict:
        """POST a query. `user_token` goes to x-ms-query-source-authorization (permission-trimmed indexes)."""
        headers = {"x-ms-query-source-authorization": user_token} if user_token else None
        return self._call("POST", f"indexes('{index}')/docs/search.post.search", body, headers=headers).json()


def _parse_time(value: str | None) -> datetime:
    if not value:
        return datetime.min.replace(tzinfo=timezone.utc)
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _error_text(response: requests.Response) -> str:
    try:
        error = response.json().get("error", {})
        return f"{error.get('code', '')} {error.get('message', '')}".strip() or response.text[:500]
    except ValueError:
        return response.text[:500]
