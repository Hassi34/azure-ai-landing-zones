"""Unit tests for pipelines/scripts (python3 -m unittest discover -s pipelines/tests)."""
import os
import stat
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"


FAKE_TERRAFORM = textwrap.dedent("""\
    #!/usr/bin/env bash
    # Records each call; `plan` exits 2 (changes) for contracts named *-changed, 0 otherwise.
    echo "$*" >> "$CALLS"
    case "$1" in
      plan)
        out=""; for a in "$@"; do case "$a" in -out=*) out="${a#-out=}" ;; esac; done
        echo plan > "$out"
        case "$out" in *-changed.tfplan) exit 2 ;; esac ;;
      show) echo '{"resource_changes": []}' ;;
    esac
    exit 0
    """)


@unittest.skipIf(sys.platform == "win32", "bash script")
class ContractsScriptTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        bin_dir = self.root / "bin"
        bin_dir.mkdir()
        tf = bin_dir / "terraform"
        tf.write_text(FAKE_TERRAFORM, encoding="utf-8")
        tf.chmod(tf.stat().st_mode | stat.S_IEXEC)
        self.config = self.root / "dev"
        (self.config / "access-contracts").mkdir(parents=True)
        (self.config / "common.tfvars").write_text("", encoding="utf-8")
        for name in ("alpha-changed", "beta", "TEMPLATE.tfvars.example"):
            fname = name if name.endswith(".example") else f"{name}.tfvars"
            (self.config / "access-contracts" / fname).write_text("", encoding="utf-8")
        self.calls = self.root / "calls.txt"
        self.env = dict(os.environ, PATH=f"{bin_dir}{os.pathsep}{os.environ['PATH']}", CALLS=str(self.calls),
                        BACKEND_TENANT_ID="t", BACKEND_SUBSCRIPTION_ID="s", BACKEND_RESOURCE_GROUP_NAME="rg",
                        BACKEND_STORAGE_ACCOUNT_NAME="st", BACKEND_CONTAINER_NAME="dev", BACKEND_USE_AZUREAD_AUTH="true")

    def tearDown(self):
        self.tmp.cleanup()

    def run_script(self, *args):
        return subprocess.run(["bash", str(SCRIPTS / "contracts.sh"), *args], capture_output=True, text=True,
                              env=self.env, cwd=self.root, check=False)

    def test_plan_then_apply_only_changed_contracts(self):
        plans, js = self.root / "plans", self.root / "json"
        r = self.run_script("plan", str(self.config), str(plans), str(js), "-destroy")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual((plans / "changed.txt").read_text().split(), ["alpha-changed"])
        self.assertIn("HAS_CHANGES;isOutput=true]true", r.stdout)
        self.assertTrue((js / "beta.json").exists())
        calls = self.calls.read_text()
        self.assertIn("key=access-contracts/alpha-changed.tfstate", calls)
        self.assertIn("key=access-contracts/beta.tfstate", calls)
        self.assertIn("-destroy", calls)
        self.assertNotIn("TEMPLATE", calls)

        self.calls.write_text("")
        r = self.run_script("apply", str(plans))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        calls = self.calls.read_text()
        self.assertIn(f"apply -input=false {plans}/alpha-changed.tfplan", calls)
        self.assertNotIn("beta", calls)

    def test_no_contracts(self):
        empty = self.root / "prod"
        empty.mkdir()
        r = self.run_script("plan", str(empty), str(self.root / "p"), str(self.root / "j"))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("HAS_CHANGES;isOutput=true]false", r.stdout)

    def test_bad_contract_name_fails(self):
        (self.config / "access-contracts" / "Bad Name.tfvars").write_text("", encoding="utf-8")
        r = self.run_script("plan", str(self.config), str(self.root / "p"), str(self.root / "j"))
        self.assertNotEqual(r.returncode, 0)


DRIFT_TERRAFORM = textwrap.dedent("""\
    #!/usr/bin/env bash
    # Remembers the last state key. State list: empty for the torn-down stack. Plan: 2 (drift) for network
    # and contract alpha, 1 (error) for platform when FAIL_PLATFORM is set, else 0.
    echo "$*" >> "$CALLS"
    key=$(cat "$CALLS.key" 2>/dev/null || true)
    case "$1" in
      init) for a in "$@"; do case "$a" in -backend-config=key=*) echo "${a#-backend-config=key=}" > "$CALLS.key" ;; esac; done ;;
      state) [ "$key" = llm-backend-onboarding.tfstate ] || echo "azurerm_resource.x" ;;
      plan)
        for a in "$@"; do case "$a" in -out=*) echo plan > "${a#-out=}" ;; esac; done
        case "$key" in
          network.tfstate | access-contracts/alpha.tfstate) exit 2 ;;
          platform.tfstate) [ -n "${FAIL_PLATFORM:-}" ] && exit 1 ;;
        esac ;;
      show) echo '{"resource_changes": []}' ;;
    esac
    exit 0
    """)

STUB_SUMMARY = 'import sys; open(sys.argv[2], "w").write(sys.argv[3])\n'
STUB_ISSUE = 'import os, sys; open(os.environ["ISSUES"], "a").write(sys.argv[1] + "\\n")\n'


@unittest.skipIf(sys.platform == "win32", "bash script")
class DriftScriptTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        bin_dir = root / "bin"
        bin_dir.mkdir()
        tf = bin_dir / "terraform"
        tf.write_text(DRIFT_TERRAFORM, encoding="utf-8")
        tf.chmod(tf.stat().st_mode | stat.S_IEXEC)
        self.platform = root / "zava-platform"
        (self.platform / "pipelines" / "scripts").mkdir(parents=True)
        (self.platform / "pipelines" / "scripts" / "plan_summary.py").write_text(STUB_SUMMARY, encoding="utf-8")
        (self.platform / "pipelines" / "scripts" / "drift_issue.py").write_text(STUB_ISSUE, encoding="utf-8")
        self.gateway = root / "gateway"
        for s in ("network", "platform", "gateway-config", "llm-backend-onboarding", "access-contracts"):
            (self.gateway / "stacks" / s).mkdir(parents=True)
        self.config = root / "dev"
        (self.config / "access-contracts").mkdir(parents=True)
        for f in ("common", "network", "platform", "gateway-config", "llm-backend-onboarding"):
            (self.config / f"{f}.tfvars").write_text("", encoding="utf-8")
        for f in ("alpha.tfvars", "beta.tfvars", "TEMPLATE.tfvars.example"):
            (self.config / "access-contracts" / f).write_text("", encoding="utf-8")
        self.calls, self.issues = root / "calls.txt", root / "issues.txt"
        self.env = dict(os.environ, PATH=f"{bin_dir}{os.pathsep}{os.environ['PATH']}", CALLS=str(self.calls),
                        ISSUES=str(self.issues), AGENT_TEMPDIRECTORY=str(root / "agent-tmp"),
                        BACKEND_TENANT_ID="t", BACKEND_SUBSCRIPTION_ID="s", BACKEND_RESOURCE_GROUP_NAME="rg",
                        BACKEND_STORAGE_ACCOUNT_NAME="st", BACKEND_CONTAINER_NAME="dev", BACKEND_USE_AZUREAD_AUTH="true")
        self.env.pop("TF_DATA_DIR", None)

    def tearDown(self):
        self.tmp.cleanup()

    def run_drift(self, **extra):
        return subprocess.run(["bash", str(SCRIPTS / "drift.sh"), "dev", str(self.config), str(self.platform)],
                              capture_output=True, text=True, env=dict(self.env, **extra), cwd=self.gateway, check=False)

    def test_drift_raises_issues_and_skips_torn_down_stacks(self):
        r = self.run_drift()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(self.issues.read_text().split(), ["aigw-dev/network", "aigw-dev/access-contracts/alpha"])
        self.assertIn("aigw-dev/llm-backend-onboarding: nothing deployed, skipped", r.stdout)
        self.assertIn("aigw-dev/platform: no drift", r.stdout)
        calls = self.calls.read_text()
        self.assertIn("key=access-contracts/beta.tfstate", calls)
        self.assertIn("plan -lock=false -detailed-exitcode", calls)
        self.assertNotIn("TEMPLATE", calls)

    def test_failed_plan_fails_the_run_after_checking_the_rest(self):
        r = self.run_drift(FAIL_PLATFORM="1")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("drift check failed for: aigw-dev/platform", r.stdout)
        self.assertIn("aigw-dev/access-contracts/alpha", self.issues.read_text())


if __name__ == "__main__":
    unittest.main()
