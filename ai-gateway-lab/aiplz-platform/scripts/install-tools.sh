#!/usr/bin/env bash
# Install pinned pipeline tools, verified by SHA-256 (brief §6.1).
#   install-tools.sh terraform [tflint] [checkov]
# terraform: version from $TERRAFORM_VERSION (vg-aiplz-common), downloaded from releases.hashicorp.com and checked
#            against HashiCorp's SHA256SUMS; warns when $TERRAFORM_VERSION_FILE (the deployed repository's
#            .terraform-version) disagrees.
# tflint, checkov: versions from pipelines/tool-versions.env.
# Binaries go to $TOOLS_DIR (default ~/.local/bin), which is prepended to PATH in Azure Pipelines.
set -euo pipefail

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=/dev/null
source "$script_dir/../pipelines/tool-versions.env"

bin_dir="${TOOLS_DIR:-$HOME/.local/bin}"
mkdir -p "$bin_dir"

case "$(uname -s)" in
  Linux) os=linux ;;
  Darwin) os=darwin ;;
  *) echo "unsupported OS $(uname -s)" >&2; exit 1 ;;
esac
case "$(uname -m)" in
  x86_64 | amd64) arch=amd64 ;;
  aarch64 | arm64) arch=arm64 ;;
  *) echo "unsupported architecture $(uname -m)" >&2; exit 1 ;;
esac

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

sha256() {
  if command -v sha256sum >/dev/null 2>&1; then sha256sum "$1" | cut -d' ' -f1; else shasum -a 256 "$1" | cut -d' ' -f1; fi
}

# verify <file> <checksums-file>: the file's name must be listed with the same hash.
verify() {
  local file="$1" sums="$2" expected actual
  expected="$(grep -E "[[:space:]]\*?$(basename "$file")\$" "$sums" | awk '{print $1}' | head -n1)"
  actual="$(sha256 "$file")"
  if [[ -z "$expected" || "$expected" != "$actual" ]]; then
    echo "checksum mismatch for $(basename "$file")" >&2
    exit 1
  fi
}

download() { curl -fsSL --retry 3 -o "$2" "$1"; }

install_terraform() {
  local version="${TERRAFORM_VERSION:-}"
  if [[ -z "$version" ]]; then
    echo "TERRAFORM_VERSION is not set (vg-aiplz-common)" >&2
    exit 1
  fi
  if [[ -n "${TERRAFORM_VERSION_FILE:-}" && -f "$TERRAFORM_VERSION_FILE" ]]; then
    local wanted
    wanted="$(tr -d '[:space:]' < "$TERRAFORM_VERSION_FILE")"
    if [[ "$wanted" != "$version" ]]; then
      echo "##vso[task.logissue type=warning]$TERRAFORM_VERSION_FILE asks for Terraform $wanted; installing $version (TERRAFORM_VERSION)."
    fi
  fi
  if command -v terraform >/dev/null 2>&1 && [[ "$(terraform version -json | python3 -c 'import json,sys; print(json.load(sys.stdin)["terraform_version"])')" == "$version" && "$(command -v terraform)" == "$bin_dir/terraform" ]]; then
    echo "terraform $version already installed"
    return
  fi
  local base="https://releases.hashicorp.com/terraform/${version}"
  local zip="terraform_${version}_${os}_${arch}.zip"
  download "$base/$zip" "$tmp/$zip"
  download "$base/terraform_${version}_SHA256SUMS" "$tmp/terraform.sums"
  verify "$tmp/$zip" "$tmp/terraform.sums"
  unzip -oq "$tmp/$zip" terraform -d "$bin_dir"
  "$bin_dir/terraform" version
}

install_tflint() {
  local base="https://github.com/terraform-linters/tflint/releases/download/v${TFLINT_VERSION}"
  local zip="tflint_${os}_${arch}.zip"
  download "$base/$zip" "$tmp/$zip"
  download "$base/checksums.txt" "$tmp/tflint.sums"
  verify "$tmp/$zip" "$tmp/tflint.sums"
  unzip -oq "$tmp/$zip" tflint -d "$bin_dir"
  "$bin_dir/tflint" --version
}

install_checkov() {
  # Ubuntu 24.04 refuses system-wide pip installs (PEP 668): checkov gets its own virtual environment.
  local venv="${TOOLS_VENV:-$HOME/.local/venvs/checkov}"
  python3 -m venv "$venv"
  "$venv/bin/pip" install --quiet --disable-pip-version-check "checkov==${CHECKOV_VERSION}"
  ln -sf "$venv/bin/checkov" "$bin_dir/checkov"
  "$bin_dir/checkov" --version
}

if [[ $# -eq 0 ]]; then
  echo "usage: $0 terraform [tflint] [checkov]" >&2
  exit 2
fi

for tool in "$@"; do
  case "$tool" in
    terraform | tflint | checkov) "install_$tool" ;;
    *) echo "unknown tool: $tool" >&2; exit 2 ;;
  esac
done

if [[ -n "${TF_BUILD:-}" ]]; then
  echo "##vso[task.prependpath]$bin_dir"
fi
