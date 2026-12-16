#!/usr/bin/env bash
# Install pinned pipeline tools (platform ADR-0114).
# Usage: install-tools.sh terraform [tflint] [gitleaks] [checkov] [trivy]
# Binaries go to $TOOLS_DIR (default ~/.local/bin); in Azure Pipelines that directory is added to PATH.
# Terraform's version comes from $TERRAFORM_VERSION_FILE (the deployed repository's .terraform-version,
# platform ADR-0130), else this repository's /.terraform-version.
set -euo pipefail

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
repo_root="${REPO_ROOT:-$(cd "$script_dir/../.." && pwd)}"
# shellcheck source=/dev/null
source "$script_dir/../tool-versions.env"
TERRAFORM_VERSION="${TERRAFORM_VERSION:-$(tr -d '[:space:]' < "${TERRAFORM_VERSION_FILE:-$repo_root/.terraform-version}")}"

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

# verify <file> <checksums-file>: the file's name must appear in the checksums file with the same hash.
verify() {
  local file="$1" sums="$2" expected actual
  expected="$(grep -E "[[:space:]]\*?$(basename "$file")\$" "$sums" | awk '{print $1}')"
  actual="$(sha256 "$file")"
  if [[ -z "$expected" || "$expected" != "$actual" ]]; then
    echo "checksum mismatch for $(basename "$file")" >&2
    exit 1
  fi
}

download() { curl -fsSL --retry 3 -o "$2" "$1"; }

install_terraform() {
  local base="https://releases.hashicorp.com/terraform/${TERRAFORM_VERSION}"
  local zip="terraform_${TERRAFORM_VERSION}_${os}_${arch}.zip"
  download "$base/$zip" "$tmp/$zip"
  download "$base/terraform_${TERRAFORM_VERSION}_SHA256SUMS" "$tmp/terraform.sums"
  verify "$tmp/$zip" "$tmp/terraform.sums"
  unzip -oq "$tmp/$zip" terraform -d "$bin_dir"
}

install_tflint() {
  local base="https://github.com/terraform-linters/tflint/releases/download/v${TFLINT_VERSION}"
  local zip="tflint_${os}_${arch}.zip"
  download "$base/$zip" "$tmp/$zip"
  download "$base/checksums.txt" "$tmp/tflint.sums"
  verify "$tmp/$zip" "$tmp/tflint.sums"
  unzip -oq "$tmp/$zip" tflint -d "$bin_dir"
}

install_gitleaks() {
  local gl_arch="x64"; [[ "$arch" == "arm64" ]] && gl_arch="arm64"
  local base="https://github.com/gitleaks/gitleaks/releases/download/v${GITLEAKS_VERSION}"
  local tgz="gitleaks_${GITLEAKS_VERSION}_${os}_${gl_arch}.tar.gz"
  download "$base/$tgz" "$tmp/$tgz"
  download "$base/gitleaks_${GITLEAKS_VERSION}_checksums.txt" "$tmp/gitleaks.sums"
  verify "$tmp/$tgz" "$tmp/gitleaks.sums"
  tar -xzf "$tmp/$tgz" -C "$bin_dir" gitleaks
}

install_trivy() {
  local tv_os="Linux"; [[ "$os" == "darwin" ]] && tv_os="macOS"
  local tv_arch="64bit"; [[ "$arch" == "arm64" ]] && tv_arch="ARM64"
  local base="https://github.com/aquasecurity/trivy/releases/download/v${TRIVY_VERSION}"
  local tgz="trivy_${TRIVY_VERSION}_${tv_os}-${tv_arch}.tar.gz"
  download "$base/$tgz" "$tmp/$tgz"
  download "$base/trivy_${TRIVY_VERSION}_checksums.txt" "$tmp/trivy.sums"
  verify "$tmp/$tgz" "$tmp/trivy.sums"
  tar -xzf "$tmp/$tgz" -C "$bin_dir" trivy
}

install_checkov() {
  # Ubuntu 24.04 blocks system-wide pip installs (PEP 668), so checkov gets its own virtual environment.
  local venv="${TOOLS_VENV:-$HOME/.local/venvs/checkov}"
  python3 -m venv "$venv"
  "$venv/bin/pip" install --quiet --disable-pip-version-check "checkov==${CHECKOV_VERSION}"
  ln -sf "$venv/bin/checkov" "$bin_dir/checkov"
}

if [[ $# -eq 0 ]]; then
  echo "usage: $0 terraform [tflint] [gitleaks] [checkov] [trivy]" >&2
  exit 2
fi

for tool in "$@"; do
  case "$tool" in
    terraform | tflint | gitleaks | checkov | trivy) "install_$tool" ;;
    *) echo "unknown tool: $tool" >&2; exit 2 ;;
  esac
  echo "installed $tool"
done

if [[ -n "${TF_BUILD:-}" ]]; then
  echo "##vso[task.prependpath]$bin_dir"
fi
