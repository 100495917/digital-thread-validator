"""Tests for the pipeline requirements and their cross-check against the ADRs."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
from click.testing import CliRunner

from mbse import pipeline_reqs
from mbse.cli import cli

REPO_ROOT = Path(__file__).resolve().parents[2]

DECISIONS = """# Architecture Decisions

## ADR-001: Digital thread store

Text.

Related requirements: RF-01.

### ADR-002: Deterministic output

Text.

Related requirements: RF-01, RNF-01.

## ADR-003: Something without links

Text.
"""


def _requirement(
    identifier: str,
    adr_refs: list[str],
    *,
    compliance: str = "met",
    change: str | None = None,
    evidence: str = "evidence.txt",
) -> str:
    lines = [
        f"id: {identifier}",
        'title: "Title"',
        "text: Cuando ocurra algo, el pipeline deberá hacer algo.",
        "description: Descripción.",
        "module: VAL",
        "type: functional",
        "verification:",
        "  method: T",
        "  criterion: Criterio.",
        "adr_refs:",
        *[f"  - {adr}" for adr in adr_refs],
        "evidence:",
        f"  - {evidence}",
        f"compliance: {compliance}",
    ]
    if change is not None:
        lines.append(f"change: {change}")
    return "\n".join(lines) + "\n"


@pytest.fixture()
def project(tmp_path: Path) -> Path:
    """A minimal project whose requirements and ADRs agree in both directions."""
    (tmp_path / "models" / "schema").mkdir(parents=True)
    shutil.copy(
        REPO_ROOT / pipeline_reqs.SCHEMA_PATH,
        tmp_path / pipeline_reqs.SCHEMA_PATH,
    )
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "decisions.md").write_text(DECISIONS, encoding="utf-8")
    (tmp_path / "evidence.txt").write_text("ok\n", encoding="utf-8")
    directory = tmp_path / "pipeline_requirements"
    directory.mkdir()
    (directory / "RF-01.yaml").write_text(
        _requirement("RF-01", ["ADR-001", "ADR-002"]), encoding="utf-8"
    )
    (directory / "RNF-01.yaml").write_text(_requirement("RNF-01", ["ADR-002"]), encoding="utf-8")
    return tmp_path


def _rules(findings: list) -> list[tuple[str, str]]:
    return [(finding.rule, finding.severity) for finding in findings]


def test_consistent_project_only_warns_about_adr_without_links(project: Path) -> None:
    findings = pipeline_reqs.validate_pipeline_requirements(project)

    assert _rules(findings) == [("PRQ-007", "warning")]
    assert "ADR-003" in findings[0].message


def test_no_pipeline_requirements_directory_is_a_no_op(tmp_path: Path) -> None:
    assert pipeline_reqs.validate_pipeline_requirements(tmp_path) == []
    assert not pipeline_reqs.has_pipeline_requirements(tmp_path)


def test_schema_violation_is_reported(project: Path) -> None:
    path = project / "pipeline_requirements" / "RF-01.yaml"
    path.write_text(path.read_text(encoding="utf-8").replace("module: VAL", "module: XYZ"))

    findings = pipeline_reqs.validate_pipeline_requirements(project)

    assert ("PRQ-001", "error") in _rules(findings)


def test_unmet_requirement_without_change_breaks_the_schema(project: Path) -> None:
    (project / "pipeline_requirements" / "RF-01.yaml").write_text(
        _requirement("RF-01", ["ADR-001", "ADR-002"], compliance="partial"), encoding="utf-8"
    )

    findings = pipeline_reqs.validate_pipeline_requirements(project)

    assert ("PRQ-001", "error") in _rules(findings)


def test_bad_id_and_file_name_mismatch(project: Path) -> None:
    (project / "pipeline_requirements" / "RF-9.yaml").write_text(
        _requirement("RF-9", ["ADR-001"]), encoding="utf-8"
    )

    messages = [f.message for f in pipeline_reqs.validate_pipeline_requirements(project)]

    assert any("does not match RF-nn or RNF-nn" in message for message in messages)


def test_unknown_adr_is_an_error(project: Path) -> None:
    (project / "pipeline_requirements" / "RNF-01.yaml").write_text(
        _requirement("RNF-01", ["ADR-002", "ADR-099"]), encoding="utf-8"
    )

    findings = pipeline_reqs.validate_pipeline_requirements(project)

    assert any(f.rule == "PRQ-003" and "ADR-099" in f.message for f in findings)


def test_requirement_citing_adr_that_does_not_list_it_back(project: Path) -> None:
    (project / "pipeline_requirements" / "RNF-01.yaml").write_text(
        _requirement("RNF-01", ["ADR-001", "ADR-002"]), encoding="utf-8"
    )

    findings = pipeline_reqs.validate_pipeline_requirements(project)

    assert any(
        f.rule == "PRQ-004" and "ADR-001 does not list RNF-01" in f.message for f in findings
    )


def test_adr_listing_requirement_that_does_not_cite_it(project: Path) -> None:
    (project / "pipeline_requirements" / "RF-01.yaml").write_text(
        _requirement("RF-01", ["ADR-001"]), encoding="utf-8"
    )

    findings = pipeline_reqs.validate_pipeline_requirements(project)

    assert any(
        f.rule == "PRQ-005" and "RF-01 does not cite ADR-002" in f.message for f in findings
    )


def test_adr_listing_unknown_requirement(project: Path) -> None:
    decisions = project / "docs" / "decisions.md"
    decisions.write_text(
        DECISIONS.replace("Related requirements: RF-01.", "Related requirements: RF-01, RF-42.")
    )

    findings = pipeline_reqs.validate_pipeline_requirements(project)

    assert any(f.rule == "PRQ-005" and "unknown requirement RF-42" in f.message for f in findings)


def test_missing_evidence_is_an_error(project: Path) -> None:
    (project / "pipeline_requirements" / "RNF-01.yaml").write_text(
        _requirement("RNF-01", ["ADR-002"], evidence="does/not/exist.py"), encoding="utf-8"
    )

    findings = pipeline_reqs.validate_pipeline_requirements(project)

    assert any(f.rule == "PRQ-006" and "does/not/exist.py" in f.message for f in findings)


def test_pending_requirement_is_a_warning_with_its_change(project: Path) -> None:
    (project / "pipeline_requirements" / "RNF-01.yaml").write_text(
        _requirement("RNF-01", ["ADR-002"], compliance="not_met", change="Arreglar X."),
        encoding="utf-8",
    )

    findings = pipeline_reqs.validate_pipeline_requirements(project)

    pending = [f for f in findings if f.rule == "PRQ-008"]
    assert [(f.severity, f.message) for f in pending] == [
        ("warning", "RNF-01 is not met: Arreglar X.")
    ]


def test_report_is_deterministic_and_lists_both_directions(project: Path) -> None:
    first = pipeline_reqs.write_report(project).read_bytes()
    second = pipeline_reqs.write_report(project).read_bytes()

    assert first == second
    text = first.decode("utf-8")
    assert "| RF-01 |" in text and "| RNF-01 |" in text
    assert "| ADR-002 | Deterministic output | RF-01, RNF-01 |" in text
    assert "| ADR-003 | Something without links | — |" in text
    assert "| Met | 2 |" in text


def test_cli_validate_pipeline_fails_on_cross_reference_error(
    project: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (project / "pipeline_requirements" / "RF-01.yaml").write_text(
        _requirement("RF-01", ["ADR-001"]), encoding="utf-8"
    )
    monkeypatch.chdir(project)

    result = CliRunner().invoke(cli, ["validate", "pipeline"])

    assert result.exit_code == 1
    assert "PRQ-005 error" in result.output
    assert "2 pipeline requirement file(s)" in result.output


def test_cli_generate_pipeline_reqs_writes_the_page(
    project: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(project)

    result = CliRunner().invoke(cli, ["generate", "pipeline-reqs"])

    assert result.exit_code == 0
    assert (project / pipeline_reqs.REPORT_PATH).is_file()


def test_repository_pipeline_requirements_are_consistent() -> None:
    findings = pipeline_reqs.validate_pipeline_requirements(REPO_ROOT)

    errors = [f for f in findings if f.severity == "error"]
    assert errors == []
