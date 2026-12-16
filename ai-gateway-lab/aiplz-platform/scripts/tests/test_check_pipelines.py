from __future__ import annotations

from pathlib import Path

import pytest

import check_pipelines as cp

TEMPLATE = """\
parameters:
  - name: environment
    type: string
    values: [dev, prod]
  - name: apply
    type: boolean
    default: true
  - name: stacks
    type: object
    default: []
stages:
  - stage: plan_${{ parameters.environment }}
    jobs: []
"""


def repo(tmp_path: Path, pipeline: str, template: str = TEMPLATE) -> dict[str, Path]:
    root = tmp_path / "aiplz-platform"
    (root / "pipelines" / "templates").mkdir(parents=True)
    (root / "pipelines" / "templates" / "stage.yml").write_text(template, encoding="utf-8")
    (root / "pipelines" / "main.yml").write_text(pipeline, encoding="utf-8")
    return {"aiplz-platform": root}


def errors(tmp_path: Path, pipeline: str, template: str = TEMPLATE) -> list[str]:
    return cp.check_repositories(repo(tmp_path, pipeline, template), allow_missing=False).errors


def test_a_correct_reference_passes(tmp_path: Path) -> None:
    pipeline = "stages:\n  - template: templates/stage.yml\n    parameters:\n      environment: dev\n      apply: false\n"
    assert errors(tmp_path, pipeline) == []


def test_conditional_parameters_count_as_passed(tmp_path: Path) -> None:
    pipeline = (
        "parameters:\n  - name: env\n    type: string\n    default: dev\n"
        "stages:\n  - template: templates/stage.yml\n    parameters:\n"
        "      ${{ if eq(parameters.env, 'dev') }}:\n        environment: dev\n"
    )
    assert errors(tmp_path, pipeline) == []


@pytest.mark.parametrize(
    ("pipeline", "message"),
    [
        ("stages:\n  - template: templates/missing.yml\n", "does not exist"),
        (
            "stages:\n  - template: templates/stage.yml\n    parameters:\n      environment: dev\n      colour: blue\n",
            "'colour' is not declared",
        ),
        ("stages:\n  - template: templates/stage.yml\n", "required parameter 'environment'"),
        ("stages:\n  - template: templates/stage.yml\n    parameters:\n      environment: test\n", "not one of"),
        ("stages:\n  - template: templates/stage.yml\n    parameters:\n      environment: dev\n      apply: maybe\n", "expects a boolean"),
        ("stages:\n  - template: templates/stage.yml\n    parameters:\n      environment: dev\n      stacks: network\n", "expects object"),
        ("jobs:\n  - template: templates/stage.yml\n    parameters:\n      environment: dev\n", "stages template inserted into jobs"),
        ("stages:\n  - template: stage.yml@gwcfg\n", "not available"),
        ("stages:\n  - template: x.yml@nowhere\n", "unknown repository alias"),
        ("stages: [a, ${{ parameters.x }}]\n", "does not parse"),
        ("stages:\n  - stage: a\n    ${{ else }}:\n      x: 1\n    ${{ else }}:\n      y: 2\n", "duplicate key"),
    ],
)
def test_problems_are_reported(tmp_path: Path, pipeline: str, message: str) -> None:
    found = errors(tmp_path, pipeline)
    assert any(message in e for e in found), found


def test_undeclared_parameter_use_is_reported(tmp_path: Path) -> None:
    template = TEMPLATE.replace("plan_${{ parameters.environment }}", "plan_${{ parameters.enviroment }}")
    pipeline = "stages:\n  - template: templates/stage.yml\n    parameters:\n      environment: dev\n"
    assert any("parameters.enviroment is used but not declared" in e for e in errors(tmp_path, pipeline, template))


def test_missing_repositories_can_be_allowed(tmp_path: Path) -> None:
    report = cp.check_repositories(repo(tmp_path, "stages:\n  - template: stage.yml@agent\n"), allow_missing=True)
    assert report.errors == []
    assert len(report.warnings) == 1


def test_the_lab_pipelines_are_consistent(lab_root: Path) -> None:
    repos = {name: lab_root / name for name in cp.ALIASES.values() if (lab_root / name / "pipelines").is_dir()}
    if len(repos) < 3:
        pytest.skip("the three repositories are not side by side")
    report = cp.check_repositories(repos, allow_missing=False)
    assert report.errors == []
    assert report.references > 50


def test_aliases_follow_the_files_cross_project_resources(tmp_path: Path) -> None:
    pipeline = (
        "resources:\n  repositories:\n    - repository: tpl\n      type: git\n      name: ai-platform/aiplz-platform\n"
        "stages:\n  - template: pipelines/templates/stage.yml@tpl\n    parameters:\n      environment: dev\n"
    )
    assert errors(tmp_path, pipeline) == []
