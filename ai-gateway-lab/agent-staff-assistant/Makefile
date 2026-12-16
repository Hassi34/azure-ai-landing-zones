# agent-staff-assistant, the staff assistant WORKLOAD (several agents, one landing zone; aiplz-platform ADR-052): every
# check CI runs, runnable on a laptop. Tool paths are overridable, for example:
#   make all PYTHON=~/venvs/sta/bin/python TFLINT=~/bin/tflint CHECKOV=~/venvs/tools/bin/checkov
# Terraform's working data and the tool caches stay outside the repository (it may live in a synced folder):
#   make all TF_DATA_DIR=/tmp/tfdata/agent TF_PLUGIN_CACHE_DIR=/tmp/tf-plugin-cache RUFF_CACHE_DIR=/tmp/ruff-cache
# Nothing here talks to Azure: `terraform init -backend=false`, mocked `terraform test`, no plan or apply.

SHELL := /bin/bash
.SHELLFLAGS := -eu -o pipefail -c
.DEFAULT_GOAL := help

# ---------------------------------------------------------------------------------------------- tools
PYTHON    ?= python3
PIP       ?= $(PYTHON) -m pip
RUFF      ?= $(PYTHON) -m ruff
PYTEST    ?= $(PYTHON) -m pytest
UV        ?= uv
TERRAFORM ?= terraform
TFLINT    ?= tflint
CHECKOV   ?= checkov
DOCKER    ?= docker
TFDOCS    ?= terraform-docs

# ---------------------------------------------------------------------------------------------- locations
INFRA        := infra
# Every container agent is a folder agents/<name>/ with its own pyproject.toml, Dockerfile, package, smoke package
# and unit tests; pyproject.toml at the root configures the workload's own tests (tests/).
AGENTS       := $(patsubst %/pyproject.toml,%,$(sort $(wildcard agents/*/pyproject.toml)))
# The platform repository checked out next to this one; relative to infra/ for the offline override.
PLATFORM_REL ?= ../../aiplz-platform
OVERRIDE     := $(INFRA)/zz_offline_override.tf
IMAGE_TAG    ?= local

# Offline checks must never reach Azure DevOps: git may not prompt or open a browser to sign in.
export GIT_TERMINAL_PROMPT := 0
export GCM_INTERACTIVE := never

export PYTHONDONTWRITEBYTECODE := 1
export TF_IN_AUTOMATION := 1
export TF_INPUT := 0
# Caches default to the system temp folder, never the repository; override any of them from the environment.
TMP_ROOT ?= $(or $(TMPDIR),/tmp)
export TF_DATA_DIR ?= $(TMP_ROOT)/tfdata/agent-staff-assistant/infra
export TF_PLUGIN_CACHE_DIR ?= $(TMP_ROOT)/tf-plugin-cache
export RUFF_CACHE_DIR ?= $(TMP_ROOT)/ruff-cache/agent-staff-assistant
export PYTEST_ADDOPTS ?= -p no:cacheprovider

.PHONY: help all python lint format test lock tf offline clean-offline init fmt fmt-check validate tf-test tflint \
        checkov tf-lock docs docker-build

help: ## List the targets
	@grep -hE '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-14s %s\n", $$1, $$2}'

all: python tf ## Every offline check (CI): Python lint + tests, then Terraform fmt, validate, test, tflint, checkov

# ---------------------------------------------------------------------------------------------- Python
python: lint test ## Python lint and unit tests (every agent, and the workload's own tests)

lint: ## ruff lint + format check: each agent with its own config, then the workload's tests
	@set -e; for d in $(AGENTS); do echo "== ruff $$d"; \
	  $(RUFF) check --config $$d/pyproject.toml $$d; $(RUFF) format --check --config $$d/pyproject.toml $$d; done
	$(RUFF) check --config pyproject.toml tests
	$(RUFF) format --check --config pyproject.toml tests

format: ## ruff fix + format (every agent and the workload's tests)
	@set -e; for d in $(AGENTS); do \
	  $(RUFF) check --fix --config $$d/pyproject.toml $$d; $(RUFF) format --config $$d/pyproject.toml $$d; done
	$(RUFF) check --fix --config pyproject.toml tests
	$(RUFF) format --config pyproject.toml tests

test: ## Unit tests of every agent (fakes only, no network), then the workload's layout and pipeline-list tests
	@set -e; for d in $(AGENTS); do echo "== pytest $$d"; $(PYTEST) -c $$d/pyproject.toml --rootdir $$d; done
	$(PYTEST) -c pyproject.toml --rootdir .

lock: ## Re-lock each agent's Python dependencies with hashes for the image's Python (3.12, every platform)
	@set -e; for d in $(AGENTS); do echo "== lock $$d"; \
	  (cd $$d && $(UV) pip compile requirements.in --universal --python-version 3.12 --generate-hashes \
	    --no-header --annotation-style line -o requirements.txt && \
	  $(UV) pip compile requirements-dev.in --universal --python-version 3.12 --generate-hashes \
	    --no-header --annotation-style line -o requirements-dev.txt); done

docker-build: ## Build every agent's image from its own folder (needs a Docker daemon)
	@set -e; for d in $(AGENTS); do echo "== docker build $$d"; \
	  $(DOCKER) build --platform linux/amd64 -t $$(basename $$d):$(IMAGE_TAG) $$d; done

# ---------------------------------------------------------------------------------------------- Terraform
tf: fmt-check offline init validate tf-test tflint checkov ## Terraform checks against the sibling aiplz-platform modules

offline: ## Point aiplz-platform module sources at the sibling folder (git-ignored override; never committed)
	@test -d "$(INFRA)/$(PLATFORM_REL)/modules" || { echo "aiplz-platform not found at $(INFRA)/$(PLATFORM_REL)"; exit 1; }
	@{ echo '# Written by `make offline`. Git-ignored: never commit.'; \
	   echo '# Redirects aiplz-platform module sources from the git tag to the sibling folder for offline checks.'; \
	   awk -v rel="$(PLATFORM_REL)" ' \
	     /^module "/ { name = $$2; gsub(/"/, "", name) } \
	     /source *= *"git::.*aiplz-platform\/\/modules\// { \
	       match($$0, /modules\/[a-z0-9-]+/); module = substr($$0, RSTART + 8, RLENGTH - 8); \
	       printf "\nmodule \"%s\" {\n  source = \"%s/modules/%s\"\n}\n", name, rel, module }' $(INFRA)/*.tf; \
	 } > $(OVERRIDE)
	@echo "wrote $(OVERRIDE)"

clean-offline: ## Remove the offline override (pipelines fetch modules by git tag)
	rm -f $(OVERRIDE)

init: offline ## terraform init without a backend (the override must exist: init would otherwise fetch from Azure Repos)
	$(TERRAFORM) -chdir=$(INFRA) init -backend=false -input=false

fmt: ## terraform fmt (writes)
	$(TERRAFORM) fmt -recursive $(INFRA)

fmt-check: ## terraform fmt check
	$(TERRAFORM) fmt -check -recursive $(INFRA)

validate: init ## terraform validate
	$(TERRAFORM) -chdir=$(INFRA) validate

tf-test: init ## terraform test (mock providers; plan only)
	$(TERRAFORM) -chdir=$(INFRA) test

tflint: offline ## tflint with the repository rules (azurerm ruleset 0.33.0)
	$(TFLINT) --init --config="$(CURDIR)/.tflint.hcl" --chdir=$(INFRA)
	$(TFLINT) --config="$(CURDIR)/.tflint.hcl" --chdir=$(INFRA)

checkov: ## checkov on infra/ and every agent's Dockerfile (accepted lab compromises are skips with reasons, .checkov.yaml)
	$(CHECKOV) --config-file .checkov.yaml

tf-lock: init ## Refresh .terraform.lock.hcl for the pipeline (linux) and laptop (macOS arm) platforms
	$(TERRAFORM) -chdir=$(INFRA) providers lock -platform=linux_amd64 -platform=darwin_arm64

docs: ## Regenerate the terraform-docs section of infra/README.md
	$(TFDOCS) -c .terraform-docs.yml $(INFRA)
