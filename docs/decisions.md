# Architecture Decisions

This document records the architectural and tooling decisions for the
digital-thread-validator project. Decisions here are binding: do not re-open
them unless a hard blocker appears. When a decision changes, edit this file and
explain the reason.

## Decisions from the project plan

| Topic | Decision |
|---|---|
| CI/CD | GitHub Actions |
| Language for tooling | Python 3.11+ |
| Requirements format | One YAML file per requirement in `requirements/` |
| Model format | YAML "system model" in `models/` (blocks, interfaces, behaviors) validated by a JSON Schema. PlantUML diagrams are *generated* from the model |
| Digital thread store | NetworkX graph serialized to JSON at `digital_thread/thread.json`. Optional Neo4j export is a stretch goal |
| Test framework | pytest with a custom `req` marker |
| Docs / site | MkDocs (Material) published to GitHub Pages |
| Security | Gitleaks, Bandit, Semgrep, pip-audit, Trivy, Checkov (for IaC), SBOM via CycloneDX |
| Deploy | Docker + Docker Compose (staging), health-check smoke test |
| Example system | Smart Thermostat Controller (small, easy to trace) |

## ADR-001: Digital thread store

The digital thread is a directed graph of requirements, model elements, code
tags, tests, and generated artifacts. It is built with NetworkX and serialized
to JSON at `digital_thread/thread.json`.

Rationale:

- JSON is diffable, reviewable, and committed with the repository.
- No external database or service is required for CI or local development.
- NetworkX is a pure-Python dependency available offline.
- A Neo4j export, if ever needed, remains an optional add-on rather than a
  requirement.

Snapshots are written to `digital_thread/history/<sha>.json`, one per pipeline
run.

Related requirements: RF-10, RF-13, RF-14, RNF-04.

## ADR-002: Deterministic output

All generated artifacts must be deterministic:

- Sort collections (requirements by ID, model elements by name or ID, graph
  nodes and edges by a stable key) before emission.
- Do not embed absolute paths, machine names, or environment-specific values in
  generated files.
- Serialize JSON with a stable key order and stable indentation.
- Given identical inputs, regenerating must produce byte-identical output, so a
  clean `git diff` is the check that generated files are current.

Rationale: determinism makes generated artifacts reviewable, prevents spurious
diffs, and lets CI fail when generation is stale.

Related requirements: RF-18, RF-19, RNF-01.

## ADR-003: No timestamps in generated files

Generated artifacts must not contain timestamps (build time, generation time,
"last updated", or any equivalent).

Rationale: timestamps break determinism and produce a diff on every run. When a
timestamp-like value is genuinely needed for provenance, it belongs in the
commit metadata, the pipeline run, or a file name, never in generated content.

Related requirements: RNF-01.

## ADR-004: Tooling fallbacks

If a tool cannot be installed or run in an offline environment, implement the
check as a minimal Python fallback and record the fallback in this document.
Fallbacks must fail closed where the real tool would: a check that cannot run
must not silently pass.

Related requirements: RNF-03, RNF-04.

### ADR-005: Phase 1: repo-local pre-commit hooks instead of remote hook repos

The Phase 1 pre-commit configuration uses only `repo: local` hooks that invoke
tools available in the development environment. It does not reference remote
hook repositories (for example, `https://github.com/pre-commit/pre-commit-hooks`
or `https://github.com/astral-sh/ruff-pre-commit`).

Rationale: remote hook repositories require network access on first install,
which is unavailable offline. Local hooks keep `pre-commit run --all-files`
working without fetching from GitHub, and they can be retargeted to published
hook repositories once CI has network access.

Related requirements: RF-01, RF-02, RF-03, RF-23.

### ADR-006: Phase 1: Gitleaks only when the binary is present

The Phase 1 secret-scanning hook runs Gitleaks only when a `gitleaks` binary is
available on the local machine. It does not download or vendor the binary.

Rationale: the Gitleaks binary is not guaranteed to be installed offline. The
hook must not fail merely because the tool is absent, but it must also not
pretend a scan happened. Full, always-on secret scanning is enforced in CI in
Phase 7. Once CI provides the binary, the same check runs unconditionally there.

Related requirements: RF-16.

### ADR-007: Phase 1: Markdown linting via markdownlint-cli (npm)

Markdown is linted with `markdownlint-cli` from npm rather than the Python
package `pymarkdownlnt`. The latter pulls in `pyjson5`, which has no buildable
wheel on the development interpreter (Python 3.15) and therefore breaks
`pip install -e .[dev]`.

Rationale: PLAN.md explicitly allows either tool. Node is available on the
development machine and in the CI runner. The check is wired into pre-commit
and CI in later phases, not into the Python dev extras.

Related requirements: RF-15.

### ADR-008: Phase 1: Python 3.11+ compatibility despite the development machine

The project targets Python 3.11+ even though the development machine may run a
newer interpreter (for example, 3.15). Code and configuration must not use
syntax or APIs unavailable in 3.11.

Rationale: CI and course evaluation environments pin 3.11. Compatibility is
enforced by running tests in CI on the supported interpreter and by avoiding
newer-only features in the tooling.

Related requirements: RNF-02.

### ADR-009: Phase 5: Graphviz for diagram rendering when PlantUML is absent

Diagram sources are generated as PlantUML (`.puml`) and Graphviz (`.dot`).
When the `dot` binary is available, `mbse generate diagrams` renders the block
diagram to SVG; otherwise only the sources are written and the documentation
embeds the equivalent Mermaid diagram.

Rationale: PLAN.md allows PlantUML or Graphviz. PlantUML requires Java plus a
jar, while Graphviz is commonly installed and is present on the development
machine.

Related requirements: RF-15.

### ADR-010: Phase 7: Security scanners degrade to Python fallbacks locally

Gitleaks, Semgrep, Trivy, and Checkov may be absent from a developer machine.
`mbse security` reports those tools as `unavailable` with a note, and CI runs
the real tools. Secret scanning always has a Python fallback so a seeded
credential fails locally as well.

`pip-audit` JSON does not expose a reliable severity for every advisory, so
every reported vulnerability is treated as high severity for the gate. This is
stricter than the real severity, which is acceptable for a fail-closed gate.

Rationale: the local environment must be usable offline without pretending a
scan ran, and CI remains the authority for tool-backed checks.

Related requirements: RF-16, RNF-03.

### ADR-011: Phase 11: Changelog without git-cliff

Release changelogs are generated by the in-repository Python implementation in
`pipeline/mbse/changelog.py`, not by `git-cliff`. The generator parses
conventional commit subjects, groups them by type in a fixed order, includes
short SHAs and referenced `REQ-nnn` identifiers, and covers the range from the
previous `v*` tag to `HEAD`, or the last 100 commits when no earlier tag exists.

Rationale: `git-cliff` is a separately installed Rust binary or a remote action,
and the release must work offline and in a minimal CI runner. `git-cliff` can
replace the renderer later behind the same `mbse changelog` interface, using the
Python generator as the fallback when the binary is unavailable. The generated
file is deterministic and contains no timestamps.

Related requirements: none (the changelog is not covered by the current pipeline requirements).

## Delivery and metrics decisions

### ADR-012: Phase 13: DORA metrics from local git history

`mbse metrics` computes deployment frequency, lead time, change failure rate,
and mean time to restore from local data: `v*` tag creation dates, commit
timestamps, `build/reports/pipeline_runs.json`, and
`build/reports/incidents.json`. The GitHub API is optional and is not required
to produce or test the metrics report.

Rationale: the pipeline must run offline and inside a plain checkout without an
API token or network access. Using git and committed report files keeps the
calculation reproducible, testable, and free of rate limits. A future GitHub API
client may enrich the same report by filling the recorded run and incident
files, but it must not become the only source.

Related requirements: RNF-04.

### ADR-013: Phase 12/13: Deployment metadata from environment variables

Staging deployments pass `DEPLOY_ENVIRONMENT` and `DEPLOY_IMAGE_TAG` to
`mbse thread update`. When `DEPLOY_ENVIRONMENT` is set, the thread adds a
`Deployment` node identified as
`deployment-<environment>-<commit>` and a `DEPLOYED_AS` edge from the commit,
and records the environment and image tag in snapshot metadata.

Rationale: environment variables are the simplest interface a workflow can set
without changing the repository or inventing a new metadata file. Deployments
are therefore part of the digital thread and remain inspectable without special
tooling, while the baseline and thread stay deterministic for identical inputs.

Related requirements: RF-13, RF-20.

## ADR-014: Neo4j export (optional, not implemented)

The Neo4j export described in the plan is not implemented. The digital thread
remains NetworkX serialized to JSON at `digital_thread/thread.json`; there is no
Neo4j dependency, service, or export command in the pipeline.

Rationale: JSON snapshots meet the traceability, diff, and review requirements
without an external database, keep CI offline-capable, and are already consumed
by the RTM, impact analysis, reports, and site. Neo4j would add operational
weight without a demonstrated query need, so it stays an optional add-on.

Related requirements: RF-13.

## Pipeline requirement decisions

ADR-015 to ADR-022 were added after the requirements review of the pipeline
itself (`pipeline_requirements/`). ADR-015 to ADR-019 record decisions the
pipeline already applies; ADR-020 to ADR-022 are proposed and require changes.

### ADR-015: Traceability through tags in the model, the code, and the tests

Status: accepted (recorded retrospectively).

Context: the pipeline must know which model element, code, and tests belong to
each requirement. A hand-maintained matrix goes stale as soon as the code
changes. The alternatives were a spreadsheet matrix, an external requirements
tool linked through OSLC (for example DOORS or Polarion), and declaring the
links inside the artifacts themselves.

Decision: every link is declared in the artifact it starts from. The model
states which requirements each element satisfies (`satisfies`) and where it is
implemented (`allocated_to`); code carries `@implements REQ-nnn` comments and
tests carry `@pytest.mark.req("REQ-nnn")`. The pipeline rebuilds the matrix and
the digital thread from those tags on every run.

Consequences: links are versioned with the code and reviewed in the same pull
request, the matrix is never out of date, and no licence or server is needed.
The approach depends on the team tagging correctly, which RF-05 mitigates by
reporting every requirement with an incomplete trace. The tag format is
project-specific rather than an interchange standard such as OSLC or ReqIF.

Related requirements: RF-04, RF-05, RF-06, RF-08.

### ADR-016: 90% requirements coverage threshold

Status: accepted (recorded retrospectively).

Context: the pipeline needs an automatic criterion to decide whether the system
is verified enough. Requirements coverage (approved requirements with at least
one passing test) is not code coverage. Requiring 100% would block the pipeline
whenever a new requirement is approved before its test exists.

Decision: a run fails when fewer than 90% of the approved requirements have at
least one passing requirement-tagged test. The threshold is a command-line
parameter; only approved requirements count.

Consequences: one requirement in progress is tolerated in a small system (12 of
13 is 92%). With 13 requirements, two uncovered requirements already block. A
passing test does not prove the test verifies the requirement well; test quality
is reviewed separately.

Related requirements: RF-09.

### ADR-017: Risk criteria for impact analysis

Status: accepted (recorded retrospectively).

Context: reviewers need to know how much attention a change deserves. The risk
level must be computed automatically, be explainable, and give the same result
for the same change. A weighted score (hard to explain) and a statistical model
of past failures (not enough data) were discarded.

Decision: fixed rules. High when the change affects a `safety` or `security`
requirement or more than 8 tests need re-running; medium when more than 3 files
change or more than 10 artifacts are affected; low otherwise. Every affected
artifact is classified as re-test, review, or impacted, and the report is
published on the pull request.

Consequences: anyone can see why a change has its risk level, and the rules are
deterministic and tested. The thresholds (8, 3, and 10) are team estimates, not
calibrated with real data, and the rules do not distinguish formatting changes
from logic changes.

Related requirements: RF-10, RF-11, RF-12, RF-25.

### ADR-018: Security gate blocking policy

Status: accepted (recorded retrospectively).

Context: the pipeline runs several scanners with different severity scales.
Blocking on every finding creates noise (bandit alone reports more than 30
low and medium findings); never blocking protects nothing.

Decision: the gate fails on any secret, any vulnerable dependency, high or
critical findings from bandit, semgrep, or Checkov, and critical findings from
Trivy. Everything else is reported without blocking. All results are also
written as SARIF 2.1.0 so GitHub can display them.

Consequences: zero tolerance for the most serious problems without blocking on
minor warnings. A false positive from the secret detector blocks the pipeline
(as in the Security #9 run caused by a quoted default in `scripts/evaluator.sh`)
and has to be rewritten or allow-listed. Medium vulnerabilities pass.

Related requirements: RF-16, RF-17.

### ADR-019: Staging deployment with one immutable Docker image per commit

Status: accepted (recorded retrospectively).

Context: the system must deploy reproducibly, roll back to an earlier version,
and run on the evaluator's own machine. Deploying source code directly to a
server (not reproducible) and Kubernetes (excessive for the scope) were
discarded.

Decision: the system is packaged as a Docker image built from
`infra/Dockerfile` and tagged with the commit SHA. The image is pushed to GitHub
Container Registry, scanned with Trivy, and started with Docker Compose; smoke
tests run after every deployment, and a failing smoke test fails the deployment.
Production requires manual approval, and rollback redeploys an earlier image
without rebuilding it.

Consequences: the deployed image is exactly the tested image, rollback is
immediate, and the same flow runs locally (`make all`) and in GitHub Actions.
Docker is required on the machine (on Windows, WSL with Docker permissions),
and there is no real production environment.

Related requirements: RF-20, RF-21, RF-24, RNF-02.

### ADR-020: Deploy to staging only after a green CI run

Status: accepted.

Context: there are two paths to staging. The deploy job inside the CI workflow
waits for tests and security, but the Deploy Staging workflow runs on every push
to `main` without waiting for anything, so a change with a blocking security
risk can still reach staging (contradicting RF-17).

Decision: only validated commits are deployed. The Deploy Staging workflow is
triggered when the CI workflow completes successfully on `main` and deploys the
commit that CI validated; the duplicate deploy and production jobs inside the CI
workflow are removed. Manual dispatch stays available to repeat a deployment.

Consequences: nothing reaches staging without passing every check. Deployment
waits for the full CI run, and if CI does not run (because of path filters) no
deployment happens either, which is why this decision goes with ADR-022.

Related requirements: RF-20.

### ADR-021: Protect the main branch

Status: proposed.

Context: marking a run as failed does not stop anyone from merging the change.
Without a GitHub rule, a pull request with a red CI can reach `main`.

Decision: enable branch protection on `main`. Every change enters through a pull
request, and the CI and Security checks must pass before merging.

Consequences: the pipeline protects instead of only warning, and the team works
with branches and pull requests, which also leaves a record of the process. A
direct push to `main` is no longer possible, even for an urgent fix, unless an
administrator disables the rule.

Related requirements: RF-22.

### ADR-022: Pipeline triggers cover every configuration item

Status: accepted.

Context: CI and Security only run when certain folders change. A change in
`scripts/`, `pyproject.toml`, `conftest.py`, or the `Makefile` does not run the
tests, and a change in `scripts/` or `tests/` does not run security on `main`.
The fix to `scripts/evaluator.sh` could therefore not be verified in GitHub
Actions.

Decision: run CI and Security on any change to an artifact under configuration
control. Only changes limited to hand-written documentation stay excluded.
The CI path filters (push and pull request) now include `scripts/**`,
`pyproject.toml`, `conftest.py`, and `Makefile`, and the Security path filter on
pushes to `main` includes `tests/**`, `scripts/**`, `pyproject.toml`, and
`conftest.py`. Pull requests already ran Security on every change.

Consequences: no change that affects behaviour goes untested or unscanned, at
the cost of more runs and more GitHub Actions minutes.

Related requirements: RF-07, RF-16.
