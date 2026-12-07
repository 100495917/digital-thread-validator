"""Requirements of the pipeline itself and their cross-check against the ADRs.

The pipeline's own requirements live in ``pipeline_requirements/*.yaml`` (one
file per requirement, ``RF-nn`` or ``RNF-nn``). Each one cites the
architecture decisions that explain how it is met (``adr_refs``), and each ADR
in ``docs/decisions.md`` lists the requirements it supports on a
``Related requirements:`` line. This module checks both directions:

* ``PRQ-001`` the file conforms to ``models/schema/pipeline_requirement.schema.json``
* ``PRQ-002`` the ID is well formed, matches the file name, and is unique
* ``PRQ-003`` every cited ADR exists in ``docs/decisions.md``
* ``PRQ-004`` every cited ADR lists the requirement back
* ``PRQ-005`` every requirement an ADR lists exists and cites that ADR
* ``PRQ-006`` every evidence path exists in the repository
* ``PRQ-007`` (warning) an ADR without a ``Related requirements:`` line
* ``PRQ-008`` (warning) a requirement that is not yet met or demonstrated

``write_report`` renders ``docs/generated/pipeline_requirements.md``. Output is
deterministic and contains no timestamps.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator

from mbse.findings import Finding, sort_findings

REQUIREMENTS_DIR = Path("pipeline_requirements")
SCHEMA_PATH = Path("models/schema/pipeline_requirement.schema.json")
DECISIONS_PATH = Path("docs/decisions.md")
REPORT_PATH = Path("docs/generated/pipeline_requirements.md")

ID_PATTERN = re.compile(r"^(RF|RNF)-\d{2}$")
_REQ_REF = re.compile(r"\b(?:RF|RNF)-\d{2}\b")
_ADR_HEADING = re.compile(r"^#{2,3}\s+(ADR-\d{3})\b")
_RELATED = re.compile(r"^Related requirements:\s*(.*)$", re.IGNORECASE)

COMPLIANCE_LABELS = {
    "met": "Met",
    "partial": "Partial",
    "not_met": "Not met",
    "not_demonstrated": "Not demonstrated",
}
_COMPLIANCE_ORDER = ("met", "partial", "not_met", "not_demonstrated")


@dataclass(frozen=True)
class PipelineRequirement:
    """One requirement of the pipeline, loaded from ``pipeline_requirements/``."""

    id: str
    title: str
    text: str
    module: str
    type: str
    method: str
    criterion: str
    adr_refs: tuple[str, ...]
    evidence: tuple[str, ...]
    compliance: str
    change: str
    path: str
    raw: dict[str, Any] = field(compare=False, repr=False)


@dataclass(frozen=True)
class Decision:
    """One ADR heading from ``docs/decisions.md`` and its related requirements.

    ``related`` is ``None`` when the ADR has no ``Related requirements:`` line.
    """

    id: str
    title: str
    related: tuple[str, ...] | None


def has_pipeline_requirements(root: Path = Path(".")) -> bool:
    """Return whether the repository defines pipeline requirements."""
    return (Path(root) / REQUIREMENTS_DIR).is_dir()


def _as_str(value: Any) -> str:
    return "" if value is None else str(value).strip()


def _str_tuple(value: Any) -> tuple[str, ...]:
    if not isinstance(value, list):
        return ()
    return tuple(_as_str(item) for item in value if _as_str(item))


def _requirement_files(root: Path) -> list[Path]:
    directory = root / REQUIREMENTS_DIR
    if not directory.is_dir():
        return []
    return sorted(set(directory.glob("*.yaml")) | set(directory.glob("*.yml")))


def _display(path: Path, root: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def load_pipeline_requirements(
    root: Path = Path("."),
) -> tuple[list[PipelineRequirement], list[Finding]]:
    """Load every pipeline requirement; unreadable files become findings."""
    root = Path(root)
    requirements: list[PipelineRequirement] = []
    findings: list[Finding] = []
    for path in _requirement_files(root):
        display = _display(path, root)
        try:
            raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, yaml.YAMLError) as exc:
            message = " ".join(str(exc).split())
            findings.append(Finding(display, "PRQ-001", "error", f"cannot load: {message}"))
            continue
        if not isinstance(raw, dict):
            findings.append(Finding(display, "PRQ-001", "error", "expected a YAML mapping"))
            continue
        verification = raw.get("verification")
        verification = verification if isinstance(verification, dict) else {}
        requirements.append(
            PipelineRequirement(
                id=_as_str(raw.get("id")),
                title=_as_str(raw.get("title")),
                text=_as_str(raw.get("text")),
                module=_as_str(raw.get("module")),
                type=_as_str(raw.get("type")),
                method=_as_str(verification.get("method")),
                criterion=_as_str(verification.get("criterion")),
                adr_refs=_str_tuple(raw.get("adr_refs")),
                evidence=_str_tuple(raw.get("evidence")),
                compliance=_as_str(raw.get("compliance")),
                change=_as_str(raw.get("change")),
                path=display,
                raw=raw,
            )
        )
    return sorted(requirements, key=lambda item: item.id), findings


def load_decisions(root: Path = Path(".")) -> list[Decision] | None:
    """Parse ADR headings and their ``Related requirements:`` lines.

    Returns ``None`` when ``docs/decisions.md`` cannot be read. A section runs
    from its ADR heading to the next Markdown heading.
    """
    try:
        content = (Path(root) / DECISIONS_PATH).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    decisions: list[Decision] = []
    current_id: str | None = None
    current_title = ""
    current_related: tuple[str, ...] | None = None

    def close() -> None:
        if current_id is not None:
            decisions.append(Decision(current_id, current_title, current_related))

    for line in content.splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            close()
            match = _ADR_HEADING.match(stripped)
            current_id = match.group(1) if match else None
            current_title = (
                re.sub(r"^ADR-\d{3}:?\s*", "", stripped.lstrip("#").strip()) if match else ""
            )
            current_related = None
            continue
        if current_id is None:
            continue
        related = _RELATED.match(stripped)
        if related:
            current_related = tuple(sorted(set(_REQ_REF.findall(related.group(1)))))
    close()
    return sorted(decisions, key=lambda decision: decision.id)


def _load_schema(root: Path) -> tuple[dict[str, Any] | None, list[Finding]]:
    path = root / SCHEMA_PATH
    display = SCHEMA_PATH.as_posix()
    try:
        schema = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        message = " ".join(str(exc).split())
        return None, [Finding(display, "PRQ-001", "error", f"cannot load schema: {message}")]
    return schema, []


def _schema_findings(
    requirements: list[PipelineRequirement], schema: dict[str, Any]
) -> list[Finding]:
    validator = Draft202012Validator(schema)
    findings: list[Finding] = []
    for requirement in requirements:
        for error in sorted(validator.iter_errors(requirement.raw), key=lambda e: list(e.path)):
            location = "/".join(str(part) for part in error.path) or "<root>"
            findings.append(
                Finding(
                    requirement.path,
                    "PRQ-001",
                    "error",
                    f"{location}: {error.message}",
                    requirement.id or None,
                )
            )
    return findings


def validate_pipeline_requirements(root: Path = Path(".")) -> list[Finding]:
    """Run PRQ-001..PRQ-008 and return the sorted findings."""
    root = Path(root)
    if not has_pipeline_requirements(root):
        return []
    requirements, findings = load_pipeline_requirements(root)

    schema, schema_findings = _load_schema(root)
    findings.extend(schema_findings)
    if schema is not None:
        findings.extend(_schema_findings(requirements, schema))

    # PRQ-002: ID format, file name agreement, uniqueness.
    counts = Counter(requirement.id for requirement in requirements)
    for requirement in requirements:
        if not ID_PATTERN.match(requirement.id):
            findings.append(
                Finding(
                    requirement.path,
                    "PRQ-002",
                    "error",
                    f"id {requirement.id!r} does not match RF-nn or RNF-nn",
                )
            )
        if Path(requirement.path).stem != requirement.id:
            findings.append(
                Finding(
                    requirement.path,
                    "PRQ-002",
                    "error",
                    f"id {requirement.id!r} does not match file name "
                    f"{Path(requirement.path).name!r}",
                    requirement.id or None,
                )
            )
        if requirement.id and counts[requirement.id] > 1:
            findings.append(
                Finding(
                    requirement.path,
                    "PRQ-002",
                    "error",
                    f"duplicate id {requirement.id!r}",
                    requirement.id,
                )
            )

    decisions = load_decisions(root)
    if decisions is None:
        findings.append(
            Finding(DECISIONS_PATH.as_posix(), "PRQ-003", "error", "cannot read ADR catalog")
        )
        decisions = []
    by_adr = {decision.id: decision for decision in decisions}
    by_req = {requirement.id: requirement for requirement in requirements}

    for requirement in requirements:
        for adr in requirement.adr_refs:
            decision = by_adr.get(adr)
            if decision is None:
                findings.append(
                    Finding(
                        requirement.path,
                        "PRQ-003",
                        "error",
                        f"cites unknown {adr}",
                        requirement.id,
                    )
                )
            elif requirement.id not in (decision.related or ()):
                findings.append(
                    Finding(
                        requirement.path,
                        "PRQ-004",
                        "error",
                        f"cites {adr}, but {adr} does not list {requirement.id} "
                        "under Related requirements",
                        requirement.id,
                    )
                )
        # PRQ-006: evidence must exist.
        for evidence in requirement.evidence:
            if not (root / evidence).exists():
                findings.append(
                    Finding(
                        requirement.path,
                        "PRQ-006",
                        "error",
                        f"evidence {evidence!r} does not exist",
                        requirement.id,
                    )
                )
        # PRQ-008: pending work is visible but does not fail the run.
        if requirement.compliance in COMPLIANCE_LABELS and requirement.compliance != "met":
            label = COMPLIANCE_LABELS[requirement.compliance].lower()
            findings.append(
                Finding(
                    requirement.path,
                    "PRQ-008",
                    "warning",
                    f"{requirement.id} is {label}: {requirement.change}",
                    requirement.id,
                )
            )

    decisions_display = DECISIONS_PATH.as_posix()
    for decision in decisions:
        if decision.related is None:
            findings.append(
                Finding(
                    decisions_display,
                    "PRQ-007",
                    "warning",
                    f"{decision.id} has no 'Related requirements:' line",
                )
            )
            continue
        for requirement_id in decision.related:
            requirement = by_req.get(requirement_id)
            if requirement is None:
                findings.append(
                    Finding(
                        decisions_display,
                        "PRQ-005",
                        "error",
                        f"{decision.id} lists unknown requirement {requirement_id}",
                    )
                )
            elif decision.id not in requirement.adr_refs:
                findings.append(
                    Finding(
                        decisions_display,
                        "PRQ-005",
                        "error",
                        f"{decision.id} lists {requirement_id}, but {requirement_id} "
                        f"does not cite {decision.id}",
                        requirement_id,
                    )
                )

    return sort_findings(findings)


def _cell(value: object) -> str:
    text = " ".join(str(value or "").split())
    return text.replace("|", "\\|")


def render_report(root: Path = Path(".")) -> str:
    """Render the pipeline requirements page as deterministic Markdown."""
    root = Path(root)
    requirements, _ = load_pipeline_requirements(root)
    decisions = load_decisions(root) or []
    counts = Counter(requirement.compliance for requirement in requirements)

    lines = [
        "# Pipeline requirements",
        "",
        "Requirements of the MBSE DevOps pipeline itself, generated from",
        "`pipeline_requirements/*.yaml` by `mbse generate pipeline-reqs`. Do not edit by hand.",
        "`mbse validate pipeline` cross-checks every requirement against the ADRs in",
        "`docs/decisions.md` in both directions.",
        "",
        "## Compliance",
        "",
        "| Compliance | Requirements |",
        "| --- | --- |",
    ]
    for key in _COMPLIANCE_ORDER:
        lines.append(f"| {COMPLIANCE_LABELS[key]} | {counts.get(key, 0)} |")
    lines.append(f"| **Total** | {len(requirements)} |")
    lines += [
        "",
        "## Requirements",
        "",
        "| ID | Requirement | Module | Verification | ADR | Compliance | Pending change |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for requirement in requirements:
        lines.append(
            "| "
            + " | ".join(
                [
                    _cell(requirement.id),
                    _cell(requirement.text),
                    _cell(requirement.module),
                    _cell(f"{requirement.method}: {requirement.criterion}"),
                    _cell(", ".join(requirement.adr_refs)),
                    _cell(COMPLIANCE_LABELS.get(requirement.compliance, requirement.compliance)),
                    _cell(requirement.change),
                ]
            )
            + " |"
        )
    lines += [
        "",
        "## ADR cross-reference",
        "",
        "| ADR | Decision | Related requirements |",
        "| --- | --- | --- |",
    ]
    for decision in decisions:
        related = "—" if not decision.related else ", ".join(decision.related)
        lines.append(f"| {decision.id} | {_cell(decision.title)} | {related} |")
    return "\n".join(lines) + "\n"


def write_report(root: Path = Path(".")) -> Path:
    """Write ``docs/generated/pipeline_requirements.md`` and return its path."""
    root = Path(root)
    path = root / REPORT_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_report(root), encoding="utf-8", newline="\n")
    return path
