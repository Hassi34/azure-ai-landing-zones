#!/usr/bin/env python3
"""Create or update an Azure Boards Issue for Terraform drift (platform ADR-0119).

Usage: drift_issue.py <target> <summary.md>
Needs SYSTEM_COLLECTIONURI, SYSTEM_TEAMPROJECT, SYSTEM_ACCESSTOKEN and BUILD_BUILDID (set by Azure Pipelines).
One open Issue per target, titled "Drift: <target>"; later runs add a comment instead of a new Issue.
"""
import base64
import json
import os
import sys
import urllib.parse
import urllib.request

API = "7.1"


def request(method, url, token, body=None, content_type="application/json"):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Authorization", "Basic " + base64.b64encode(f":{token}".encode()).decode())
    req.add_header("Content-Type", content_type)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read() or b"{}")


def main(target, summary_path):
    org = os.environ["SYSTEM_COLLECTIONURI"].rstrip("/")
    project = os.environ["SYSTEM_TEAMPROJECT"]
    token = os.environ["SYSTEM_ACCESSTOKEN"]
    run_url = f"{org}/{urllib.parse.quote(project)}/_build/results?buildId={os.environ.get('BUILD_BUILDID', '')}"
    title = f"Drift: {target}"

    with open(summary_path, encoding="utf-8") as f:
        summary = f.read()
    body_html = f"<p>Drift detected by the nightly plan (<a href=\"{run_url}\">run</a>).</p><pre>{summary}</pre>"

    proj = urllib.parse.quote(project)
    wiql = {
        "query": (
            "SELECT [System.Id] FROM WorkItems WHERE [System.TeamProject] = @project "
            f"AND [System.WorkItemType] = 'Issue' AND [System.Title] = '{title}' "
            "AND [System.State] <> 'Closed' AND [System.State] <> 'Removed'"
        )
    }
    found = request("POST", f"{org}/{proj}/_apis/wit/wiql?api-version={API}", token, wiql)
    items = found.get("workItems", [])

    if items:
        wid = items[0]["id"]
        request(
            "POST",
            f"{org}/{proj}/_apis/wit/workItems/{wid}/comments?api-version={API}-preview.4",
            token,
            {"text": body_html},
        )
        print(f"drift: commented on existing Issue #{wid}")
    else:
        patch = [
            {"op": "add", "path": "/fields/System.Title", "value": title},
            {"op": "add", "path": "/fields/System.Description", "value": body_html},
            {"op": "add", "path": "/fields/System.Tags", "value": "drift; terraform"},
        ]
        created = request(
            "POST",
            f"{org}/{proj}/_apis/wit/workitems/$Issue?api-version={API}",
            token,
            patch,
            content_type="application/json-patch+json",
        )
        print(f"drift: created Issue #{created.get('id')}")
    print(f"##vso[task.logissue type=warning]{title}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(2)
    main(sys.argv[1], sys.argv[2])
