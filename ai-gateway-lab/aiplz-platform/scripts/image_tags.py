#!/usr/bin/env python3
"""Image promotion by digest, one image per container agent of a workload (ADR-012, ADR-052, brief §5.9).

Every command except login-server and move sets the step outputs `images` (a JSON map agent -> image by digest, "" for
an agent without one: the infra root's TF_VAR_images), `ref_<name>_<code>` per agent (hyphens become underscores, as
the pipelines' replace(replace(agent, '-', '_'), ':', '_') does: that agent's smoke test and promotion read it) and
`runtimeEnabled` (true when at least one agent has an image).

  image_tags.py digest  --suffix <sfx> --tag <Build.BuildId> --agents staff-assistant:asst [<agent>:<code> ...]
      the digests the build just pushed, one repository per agent (fails if a tag is missing)
  image_tags.py resolve --suffix <sfx> --environment prod --agents staff-assistant:asst [...]
      a workload's -up pipeline: per agent the digest behind env-<env>; prod falls back to env-dev ("the digest dev
      tested"); an agent without a tag yet gets no image and a warning (its app and job are not created)
  image_tags.py move    --suffix <sfx> --image <registry>/<agent>@sha256:... --tag env-dev
      after a green smoke test of that agent: point its env-<env> at exactly that digest (AcrPush is enough; no ACR
      Tasks); an empty --image (the agent had no image) moves nothing
  image_tags.py current --environment dev --agents staff-assistant:asst [...]
      CI plans: the image each agent's Container App runs now, so a plan shows infrastructure changes only
  image_tags.py login-server --suffix <sfx>
      prints cragent<workload><sfx>.azurecr.io

Agents are given as <name>:<code>: the name is the agent's image repository (and its onboarding file name), the code
names its Container App (ca-agent-<workload>-<code>-<env>, modules/naming). The registry follows the naming module
(cragent<workload><sfx>); --registry overrides it. Registry access uses `az acr login` (the identity's Entra token) and
`docker buildx imagetools`.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections.abc import Sequence
from dataclasses import dataclass

from pipeline_lib import ENVIRONMENTS, CommandError, LabNames, Runner, az_not_found, error, set_output, warning

DIGEST = re.compile(r"^sha256:[0-9a-f]{64}$")
REFERENCE = re.compile(r"^(?P<registry>[a-z0-9.-]+)/(?P<repo>[a-z0-9._/-]+)@(?P<digest>sha256:[0-9a-f]{64})$")
AGENT = re.compile(r"^(?P<name>[a-z][a-z0-9]*(?:-[a-z0-9]+)*):(?P<code>[a-z][a-z0-9]{1,7})$")


class TagNotFoundError(RuntimeError):
    pass


@dataclass(frozen=True, slots=True)
class Agent:
    name: str  # the image repository and the onboarding file name
    code: str  # in the agent's resource names

    @property
    def output(self) -> str:
        """Step output of this agent's image (output names take letters, digits and underscores)."""
        return f"ref_{self.name}_{self.code}".replace("-", "_")


def parse_agents(values: Sequence[str]) -> list[Agent]:
    agents = []
    for value in values:
        match = AGENT.match(value)
        if not match:
            raise ValueError(f"--agents takes <name>:<code> (for example staff-assistant:asst), not {value!r}")
        agents.append(Agent(match["name"], match["code"]))
    if len({a.name for a in agents}) != len(agents) or len({a.code for a in agents}) != len(agents):
        raise ValueError("--agents lists an agent name or code twice")
    return agents


def login_server(registry: str) -> str:
    return registry if registry.endswith(".azurecr.io") else f"{registry}.azurecr.io"


def acr_login(runner: Runner, registry: str) -> None:
    runner.run(["az", "acr", "login", "--name", registry.removesuffix(".azurecr.io"), "--output", "none"])


def digest_of(runner: Runner, image: str) -> str:
    """Digest of an image reference (tag or digest) as stored in the registry."""
    result = runner.run(["docker", "buildx", "imagetools", "inspect", image, "--format", "{{json .Manifest}}"], check=False)
    if result.code != 0:
        text = result.stderr.lower()
        if "not found" in text or "manifest unknown" in text:
            raise TagNotFoundError(image)
        raise CommandError(["docker", "buildx", "imagetools", "inspect", image], result.code, result.stderr)
    manifest = json.loads(result.stdout)
    digest = str(manifest.get("digest", ""))
    if not DIGEST.match(digest):
        raise RuntimeError(f"no digest for {image}: {result.stdout[:200]}")
    return digest


def by_digest(registry: str, repository: str, digest: str) -> str:
    return f"{login_server(registry)}/{repository}@{digest}"


def publish(agents: Sequence[Agent], images: dict[str, str]) -> None:
    for agent in agents:
        set_output(agent.output, images.get(agent.name, ""))
    set_output("images", json.dumps({a.name: images.get(a.name, "") for a in agents}, separators=(",", ":")))
    set_output("runtimeEnabled", any(images.get(a.name) for a in agents))


def cmd_digest(runner: Runner, registry: str, agents: Sequence[Agent], tag: str) -> dict[str, str]:
    images = {}
    for agent in agents:
        ref = by_digest(registry, agent.name, digest_of(runner, f"{login_server(registry)}/{agent.name}:{tag}"))
        print(f"{agent.name}:{tag} -> {ref}")
        images[agent.name] = ref
    publish(agents, images)
    return images


def resolve_one(runner: Runner, registry: str, agent: Agent, tag: str, fallback: str | None) -> str:
    for candidate in [tag, *([fallback] if fallback else [])]:
        try:
            ref = by_digest(registry, agent.name, digest_of(runner, f"{login_server(registry)}/{agent.name}:{candidate}"))
        except TagNotFoundError:
            print(f"{agent.name}:{candidate} does not exist")
            continue
        if candidate != tag:
            warning(f"{agent.name}:{tag} does not exist; using {candidate} (the digest dev tested): {ref}")
        else:
            print(f"{agent.name}:{tag} -> {ref}")
        return ref
    warning(
        f"no image of {agent.name} tagged {tag}{' or ' + fallback if fallback else ''} yet: its app and smoke job are "
        "not created (runtime off for that agent). Run the workload's CD pipeline once (a green smoke test tags "
        "env-dev), then its -up pipeline again (for the staff assistant, in project agent-sta: agent-staff-assistant-cd, "
        "then agent-staff-assistant-up)."
    )
    return ""


def cmd_resolve(runner: Runner, registry: str, agents: Sequence[Agent], tag: str, fallback: str | None) -> dict[str, str]:
    images = {agent.name: resolve_one(runner, registry, agent, tag, fallback) for agent in agents}
    publish(agents, images)
    return images


def cmd_move(runner: Runner, registry: str, image: str, tag: str) -> None:
    if not image:
        print(f"no image for this agent in this run: {tag} stays where it is")
        return
    match = REFERENCE.match(image)
    if not match:
        raise ValueError(f"--image must be <registry>/<repository>@sha256:<digest>, not {image!r}")
    if match["registry"] != login_server(registry):
        raise ValueError(f"--image is in {match['registry']}, not the workload's registry {login_server(registry)}")
    target = f"{login_server(registry)}/{match['repo']}:{tag}"
    # --prefer-index=false copies the manifest as it is, so the tag points at the tested digest itself rather than a
    # new index that wraps it. verify on the first deployment: buildx on the hosted agent supports the flag.
    runner.run(["docker", "buildx", "imagetools", "create", "--prefer-index=false", "--tag", target, image])
    moved = digest_of(runner, target)
    if moved != match["digest"]:
        raise RuntimeError(f"{target} points at {moved}, not {match['digest']}")
    print(f"{target} -> {match['digest']}")


def current_one(runner: Runner, resource_group: str, container_app: str) -> str:
    result = runner.run(
        [
            "az",
            "containerapp",
            "show",
            "--resource-group",
            resource_group,
            "--name",
            container_app,
            "--query",
            "properties.template.containers[0].image",
            "--output",
            "tsv",
        ],
        check=False,
    )
    if result.code != 0:
        if az_not_found(result.stderr):
            print(f"{container_app} does not exist (runtime off): planning that agent without an app")
            return ""
        raise CommandError(["az", "containerapp", "show"], result.code, result.stderr)
    ref = result.stdout.strip()
    print(f"{container_app} runs {ref}")
    return ref


def cmd_current(runner: Runner, names: dict[str, LabNames], agents: Sequence[Agent]) -> dict[str, str]:
    images = {a.name: current_one(runner, names[a.name].landing_zone_resource_group, names[a.name].container_app) for a in agents}
    publish(agents, images)
    return images


def registry_of(args: argparse.Namespace) -> str:
    if args.registry:
        return args.registry
    return LabNames(environment="dev", suffix=args.suffix, workload_code=args.workload_code).container_registry


def env_tag(environment: str) -> str:
    return f"env-{environment}"


def main(argv: Sequence[str] | None = None, runner: Runner | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("digest", "resolve", "move", "login-server", "current"):
        p = sub.add_parser(name)
        p.add_argument("--workload-code", default="sta")
        if name != "current":
            p.add_argument("--suffix", help="NAME_SUFFIX of vg-aiplz-common")
            p.add_argument("--registry", help="override of the registry name")
            p.add_argument("--no-login", action="store_true", help="docker is already logged in to the registry")
        if name in ("digest", "resolve", "current"):
            p.add_argument("--agents", nargs="+", required=True, help="the container agents, <name>:<code>")
        if name in ("digest", "move"):
            p.add_argument("--tag", required=True)
        if name in ("resolve", "current"):
            p.add_argument("--environment", required=True, choices=list(ENVIRONMENTS))
        if name == "move":
            p.add_argument("--image", required=True, help="the tested image by digest; empty: nothing to move")
        if name == "current":
            p.add_argument("--location", default="eastus2")
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    runner = runner or Runner()
    try:
        agents = parse_agents(getattr(args, "agents", None) or [])
        if args.command == "current":
            names = {
                a.name: LabNames(environment=args.environment, location=args.location, workload_code=args.workload_code, agent_code=a.code)
                for a in agents
            }
            cmd_current(runner, names, agents)
            return 0
        if not args.suffix and not args.registry:
            raise ValueError("--suffix (or --registry) is required")
        registry = registry_of(args)
        if args.command == "login-server":
            print(login_server(registry))
            return 0
        if args.command == "move" and not args.image:
            cmd_move(runner, registry, args.image, args.tag)
            return 0
        if not args.no_login:
            acr_login(runner, registry)
        if args.command == "digest":
            cmd_digest(runner, registry, agents, args.tag)
        elif args.command == "resolve":
            fallback = env_tag("dev") if args.environment == "prod" else None
            cmd_resolve(runner, registry, agents, env_tag(args.environment), fallback)
        else:
            cmd_move(runner, registry, args.image, args.tag)
    except (CommandError, RuntimeError, ValueError) as exc:
        error(f"image_tags: {exc}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
