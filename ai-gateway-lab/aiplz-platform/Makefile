# aiplz-platform: offline checks (brief §9). Nothing here contacts Azure, Entra or Azure DevOps.
#   make all     fmt-check, validate, test, tfvars-check, lint, checkov, python (scripts/ and functions/)
#   make docs    terraform-docs into every module/stack README
# Tool paths are overridable: make all TFLINT=/path/to/tflint CHECKOV=/path/to/checkov

SHELL := /bin/bash
.SHELLFLAGS := -eu -o pipefail -c
.DEFAULT_GOAL := help

TERRAFORM      ?= terraform
TFLINT         ?= tflint
CHECKOV        ?= checkov
TERRAFORM_DOCS ?= terraform-docs
RUFF           ?= ruff
PYTEST         ?= pytest

# .terraform/ never lands in the (OneDrive-synced) repository: one data directory per configuration, outside it.
TF_DATA_ROOT        ?= $(or $(TMPDIR),/tmp)/tfdata/aiplz-platform
TF_PLUGIN_CACHE_DIR ?= $(or $(TMPDIR),/tmp)/tf-plugin-cache
# Tool caches stay out of the repository (it syncs to OneDrive): ruff and pytest caches in TMPDIR, no .pyc files.
export RUFF_CACHE_DIR ?= $(or $(TMPDIR),/tmp)/ruff-cache/aiplz-platform
export PYTHONDONTWRITEBYTECODE := 1
export PYTEST_ADDOPTS ?= -p no:cacheprovider

# Offline checks must never reach Azure DevOps: git may not prompt or open a browser to sign in.
export GIT_TERMINAL_PROMPT := 0
export GCM_INTERACTIVE := never

export TF_PLUGIN_CACHE_DIR
export TF_IN_AUTOMATION := 1

MODULES    := $(patsubst %/,%,$(sort $(dir $(wildcard modules/*/terraform.tf))))
STACKS     := $(patsubst %/,%,$(sort $(dir $(wildcard stacks/*/terraform.tf))))
BOOTSTRAP  := $(patsubst %/,%,$(dir $(wildcard bootstrap/terraform.tf)))
ROOTS      := $(STACKS) $(BOOTSTRAP)
DIRS       := $(MODULES) $(ROOTS)
ENV_STACKS := network monitoring identity ai-services gateway
FUNCTIONS  := $(patsubst %/,%,$(sort $(dir $(wildcard functions/*/pyproject.toml))))

# $(call data_dir,<dir>): the TF_DATA_DIR of one configuration.
data_dir = $(TF_DATA_ROOT)/$(subst /,-,$(1))

.PHONY: help all fmt fmt-check init validate test tfvars-check lint-init lint checkov python docs offline offline-clean clean

help: ## List the targets
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F ':.*## ' '{printf "  %-14s %s\n", $$1, $$2}'

all: fmt-check validate test tfvars-check lint checkov python ## Every offline check (CI runs this)

fmt: ## Format all Terraform files
	$(TERRAFORM) fmt -recursive

fmt-check: ## Fail on unformatted Terraform files
	$(TERRAFORM) fmt -check -recursive -diff

init: ## terraform init -backend=false everywhere (roots keep their committed lock file)
	@mkdir -p "$(TF_PLUGIN_CACHE_DIR)"
	@for d in $(MODULES); do echo "init $$d"; \
	  TF_DATA_DIR="$(TF_DATA_ROOT)/$${d//\//-}" $(TERRAFORM) -chdir=$$d init -backend=false -input=false >/dev/null; done
	@for d in $(ROOTS); do echo "init $$d"; \
	  TF_DATA_DIR="$(TF_DATA_ROOT)/$${d//\//-}" $(TERRAFORM) -chdir=$$d init -backend=false -input=false -lockfile=readonly >/dev/null; done

validate: init ## terraform validate everywhere
	@for d in $(DIRS); do echo "validate $$d"; \
	  TF_DATA_DIR="$(TF_DATA_ROOT)/$${d//\//-}" $(TERRAFORM) -chdir=$$d validate -no-color; done

test: init ## terraform test (mocked providers) everywhere
	@for d in $(DIRS); do if [ -d $$d/tests ]; then echo "test $$d"; \
	  TF_DATA_DIR="$(TF_DATA_ROOT)/$${d//\//-}" $(TERRAFORM) -chdir=$$d test -no-color; fi; done

tfvars-check: init ## Plan every stack with its committed environments/*.tfvars (mocked providers)
	@for env in dev prod; do for s in $(ENV_STACKS); do echo "tfvars $$env/$$s"; \
	  TF_DATA_DIR="$(call data_dir,stacks/$$s)" $(TERRAFORM) -chdir=stacks/$$s test -no-color -test-directory=tests/environments \
	    -var-file=../../environments/$$env/$$s.tfvars -var environment=$$env; done; done
	@echo "tfvars shared/governance"; \
	  TF_DATA_DIR="$(call data_dir,stacks/governance)" $(TERRAFORM) -chdir=stacks/governance test -no-color \
	    -test-directory=tests/environments -var-file=../../environments/shared/governance.tfvars

lint-init: ## Install the tflint plugins named in .tflint.hcl (once per machine; TFLINT_PLUGIN_DIR honoured)
	$(TFLINT) --init --config=$(CURDIR)/.tflint.hcl

lint: init ## tflint (repo .tflint.hcl, azurerm ruleset) everywhere; any finding fails, as in CI (warnings included)
	@status=0; for d in $(DIRS); do echo "tflint $$d"; \
	  TF_DATA_DIR="$(TF_DATA_ROOT)/$${d//\//-}" $(TFLINT) --chdir=$$d --config=$(CURDIR)/.tflint.hcl || status=1; done; \
	exit $$status

checkov: ## checkov with .checkov.yaml (lab compromises are inline skips that name their ADR)
	$(CHECKOV) --config-file .checkov.yaml

python: ## ruff + pytest for scripts/ and every functions/<app>/ (each with its own pyproject.toml)
	@set -e; if [ -n "$$(find scripts -name '*.py' 2>/dev/null | head -1)" ]; then \
	  $(RUFF) check scripts; $(RUFF) format --check scripts; \
	  if [ -n "$$(find scripts -name 'test_*.py' 2>/dev/null | head -1)" ]; then $(PYTEST) -q scripts; fi; \
	else echo "no Python in scripts/"; fi
	@set -e; for d in $(FUNCTIONS); do echo "python $$d"; \
	  $(RUFF) check $$d; $(RUFF) format --check $$d; $(PYTEST) -q $$d; done

docs: ## Regenerate the terraform-docs section of every module/stack README
	@for d in $(MODULES) $(STACKS); do $(TERRAFORM_DOCS) -c .terraform-docs.yml $$d; done

# Module sources of the form git::https://dev.azure.com/.../aiplz-platform//modules/<name>?ref=<tag> are pointed at
# the local folder through a git-ignored override file, so offline checks never fetch from Azure Repos. Every module
# source in this repository is already local, so here it finds nothing; the other repositories do the same thing.
offline: ## Write zz_offline_override.tf next to every root that uses a git:: aiplz-platform module
	@for d in $(ROOTS); do \
	  up=$$(echo "$$d/" | sed -E 's#[^/]+/#../#g'); \
	  body=$$(awk -v up="$$up" ' \
	    /^[[:space:]]*module[[:space:]]+"/ { split($$0, q, "\""); name = q[2] } \
	    /source[[:space:]]*=[[:space:]]*"git::[^"]*aiplz-platform\/\/modules\// { \
	      s = $$0; sub(/.*\/\/modules\//, "", s); sub(/[?"].*/, "", s); \
	      printf "module \"%s\" {\n  source = \"%smodules/%s\"\n}\n\n", name, up, s }' $$d/*.tf); \
	  if [ -n "$$body" ]; then \
	    printf '# Generated by make offline: local module sources for offline checks. Never commit.\n\n%s\n' "$$body" > $$d/zz_offline_override.tf; \
	    echo "wrote $$d/zz_offline_override.tf"; fi; \
	done

offline-clean: ## Remove the offline override files
	@find . -name zz_offline_override.tf -not -path '*/.terraform/*' -print -delete

clean: offline-clean ## Remove this repo's Terraform data directories and module lock files
	@case "$(TF_DATA_ROOT)" in \
	  */tfdata/aiplz-platform) find "$(TF_DATA_ROOT)" -mindepth 1 -maxdepth 1 -type d -name '*-*' -exec rm -r -- {} + 2>/dev/null || true ;; \
	  *) echo "refusing to clean an unexpected TF_DATA_ROOT: $(TF_DATA_ROOT)"; exit 1 ;; \
	esac
	@find modules -name .terraform.lock.hcl -delete
