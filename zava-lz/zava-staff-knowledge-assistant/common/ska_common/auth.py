"""Credentials for the release tools (ska ADR-0112).

In Azure Pipelines the tools sign in as the landing zone's vended identity through workload identity
federation with the vended service connection (`AzurePipelinesCredential`), the same OIDC route the shared
Terraform steps use (platform ADR-0115). No service connection name is needed at compile time and no
secret is stored. Outside a pipeline, `DefaultAzureCredential` picks up `az login` or a developer sign-in.
"""

from __future__ import annotations

import os
from typing import Mapping

# Environment variables the pipeline sets on each step (pipelines/templates/release-steps.yml).
PIPELINE_ENV = ("SKA_TENANT_ID", "SKA_CLIENT_ID", "SKA_SERVICE_CONNECTION_ID", "SYSTEM_ACCESSTOKEN")


def running_in_pipeline(env: Mapping[str, str] | None = None) -> bool:
    """True when every variable the pipeline credential needs is present and non-empty."""
    env = os.environ if env is None else env
    return all(env.get(name) for name in PIPELINE_ENV)


def get_credential(env: Mapping[str, str] | None = None):
    """Return a TokenCredential: AzurePipelinesCredential in a pipeline, DefaultAzureCredential elsewhere."""
    env = os.environ if env is None else env
    if running_in_pipeline(env):
        from azure.identity import AzurePipelinesCredential

        return AzurePipelinesCredential(
            tenant_id=env["SKA_TENANT_ID"],
            client_id=env["SKA_CLIENT_ID"],
            service_connection_id=env["SKA_SERVICE_CONNECTION_ID"],
            system_access_token=env["SYSTEM_ACCESSTOKEN"],
        )
    partial = [name for name in PIPELINE_ENV if env.get(name)]
    if partial:
        missing = [name for name in PIPELINE_ENV if not env.get(name)]
        raise RuntimeError(f"Pipeline sign-in is half configured: {', '.join(missing)} missing.")
    from azure.identity import DefaultAzureCredential

    return DefaultAzureCredential(exclude_interactive_browser_credential=True)
