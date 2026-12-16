# aiplz-gateway-config: every offline check, the same locally and in CI (brief 9). Nothing here talks to Azure.
#   make offline   redirect aiplz-platform git module sources to ../aiplz-platform (git-ignored override files)
#   make all       fmt-check, rules, offline, validate, test, lint, checkov, python, onboarding-check
# Tool paths are overridable, e.g. make all TFLINT=/path/to/tflint PYTHON=.venv/bin/python
# .terraform folders never live in the repository (OneDrive): TF_DATA_ROOT holds one data dir per configuration.

TERRAFORM      ?= terraform
TFLINT         ?= tflint
CHECKOV        ?= checkov
TERRAFORM_DOCS ?= terraform-docs
PYTHON         ?= python3
RUFF           ?= ruff
PYTEST         ?= $(PYTHON) -m pytest
TF_DATA_ROOT   ?= $(HOME)/.cache/aiplz-tfdata/aiplz-gateway-config
TF_PLUGIN_CACHE_DIR ?= $(HOME)/.cache/terraform-plugins

# Tool caches stay out of the repository (it syncs to OneDrive): ruff and pytest caches in TMPDIR, no .pyc files.
export RUFF_CACHE_DIR ?= $(or $(TMPDIR),/tmp)/ruff-cache/aiplz-gateway-config
export PYTHONDONTWRITEBYTECODE := 1
export PYTEST_ADDOPTS ?= -p no:cacheprovider

# Offline checks must never reach Azure DevOps: git may not prompt or open a browser to sign in.
export GIT_TERMINAL_PROMPT := 0
export GCM_INTERACTIVE := never

export TF_PLUGIN_CACHE_DIR
export TF_IN_AUTOMATION := 1

MODULES := $(sort $(patsubst %/,%,$(dir $(wildcard modules/*/main.tf))))
STACKS  := $(sort $(patsubst %/,%,$(dir $(wildcard stacks/*/main.tf))))
TF_DIRS := $(MODULES) $(STACKS)

# One TF_DATA_DIR per configuration: stacks/apis -> $(TF_DATA_ROOT)/stacks_apis
tfdata = TF_DATA_DIR=$(TF_DATA_ROOT)/$(subst /,_,$(1))

.PHONY: all fmt fmt-check rules offline offline-clean init validate test lint checkov python onboarding-check docs lock clean help

all: fmt-check rules offline validate test lint checkov python onboarding-check ## every offline check (module sources redirected to ../aiplz-platform)

help: ## list targets
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | sed -E 's/:.*## /\t/'

fmt: ## rewrite Terraform files in canonical format
	$(TERRAFORM) fmt -recursive

fmt-check: ## fail on unformatted Terraform
	$(TERRAFORM) fmt -check -recursive

rules: ## repository rules (no remote state, identical common files, module depth, policy files used)
	scripts/check_repo_rules.sh

offline: ## write zz_offline_override.tf next to each root (sibling aiplz-platform checkout)
	$(PYTHON) scripts/offline_override.py

offline-clean: ## remove the offline overrides
	$(PYTHON) scripts/offline_override.py --clean

init: $(TF_DATA_ROOT) ## terraform init -backend=false for every module and stack
	@set -e; for d in $(TF_DIRS); do echo "== init $$d"; \
	  $(call tfdata,$$d) $(TERRAFORM) -chdir=$$d init -backend=false -input=false -no-color >/dev/null; done

validate: init ## terraform validate everywhere
	@set -e; for d in $(TF_DIRS); do echo "== validate $$d"; $(call tfdata,$$d) $(TERRAFORM) -chdir=$$d validate -no-color; done

test: init ## terraform test (mocked providers, plan only) everywhere
	@set -e; for d in $(TF_DIRS); do echo "== test $$d"; $(call tfdata,$$d) $(TERRAFORM) -chdir=$$d test -no-color; done

lint: ## tflint with the repository config (set TFLINT_PLUGIN_DIR to a prepared plugin folder)
	@set -e; $(TFLINT) --init --config=$(CURDIR)/.tflint.hcl >/dev/null; \
	for d in $(TF_DIRS); do echo "== tflint $$d"; $(TFLINT) --chdir=$$d --config=$(CURDIR)/.tflint.hcl; done

checkov: ## checkov with .checkov.yaml (accepted findings are skip-checks naming their decision)
	$(CHECKOV) --config-file .checkov.yaml -d .

python: ## ruff and pytest for scripts/
	$(RUFF) check scripts
	$(RUFF) format --check scripts
	$(PYTEST)

onboarding-check: ## the CI check of onboarding/ (schemas, folder = env, file = app, unique object IDs, models, landing zones)
	$(PYTHON) scripts/check_onboarding.py onboarding

docs: ## regenerate the terraform-docs sections of module and stack READMEs
	@set -e; for d in $(TF_DIRS); do $(TERRAFORM_DOCS) -c .terraform-docs.yml $$d; done

lock: init ## refresh the root lock files for the pipeline and laptop platforms
	@set -e; for d in $(STACKS); do echo "== lock $$d"; \
	  $(call tfdata,$$d) $(TERRAFORM) -chdir=$$d providers lock -platform=linux_amd64 -platform=darwin_arm64; done

clean: ## remove Terraform data dirs of this repository
	rm -rf $(TF_DATA_ROOT)

$(TF_DATA_ROOT):
	mkdir -p $@
