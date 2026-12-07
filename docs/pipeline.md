# Pipeline

The pipeline connects engineering artifacts — requirements, the system model,
tagged code, and requirement-based tests — and produces validation results,
traceability data, generated artifacts, and security evidence.

```mermaid
flowchart LR
    A[requirements/*.yaml<br/>models/system.yaml<br/>src/thermostat<br/>tests] --> V[validate]
    A --> T[trace]
    A --> G[generate]
    A --> P[pytest]
    A --> S[security]
    V --> VR[build/reports/req_quality.json]
    T --> TR[build/reports/rtm.csv/.md/.html]
    P --> PR[build/reports/junit.xml<br/>coverage.xml<br/>req_results.json]
    PR --> C[reqcov]
    C --> CR[build/reports/reqcov.json]
    G --> GA[build/diagrams<br/>docs/generated<br/>build/openapi.json<br/>build/stubs<br/>build/reports/sbom.json]
    S --> SR[build/reports/security.json<br/>security.sarif]
    GA --> D[MkDocs site]
```

## Stages

### Validate

`mbse validate all` checks the requirement files against the requirement JSON
Schema, runs requirement quality rules, loads the system model, validates it
against the model schema, and checks model references. The same is available per
scope with `mbse validate schema`, `mbse validate reqs`, and
`mbse validate model`. Failures are printed as `path: rule severity: message`;
errors exit non-zero and the requirement quality report is written to
`build/reports/req_quality.json`.

### Trace

`mbse trace check` builds links from each requirement to model elements, code
tags, and tests, then reports traceability findings (rules `TRC-001` through
`TRC-006`) and prints traceability and verification coverage. `mbse trace rtm`
writes the requirement traceability matrix to `build/reports/rtm.csv`,
`build/reports/rtm.md`, and `build/reports/rtm.html`. The RTM includes the last
recorded test result from `build/reports/req_results.json`, plus the
`spec_refs` (specification references from `docs/specs.md`) and `adr_refs`
(architecture decisions from `docs/decisions.md`) cited by each requirement, and
a cross-reference section mapping every spec reference and ADR back to the
requirements that cite it.

### Generate

`mbse generate` writes deterministic artifacts; it accepts `diagrams`, `docs`,
`openapi`, `test-stubs`, `sbom`, or `all`.

| Target | Output |
|---|---|
| `diagrams` | `build/diagrams/block-definition.puml`, `requirements.puml`, `block-definition.dot`, plus `block-definition.svg` when Graphviz `dot` is installed |
| `docs` | `docs/generated/requirements.md`, `architecture.md`, `rtm.md` rendered from Jinja2 templates |
| `openapi` | `build/openapi.json` from `thermostat.api.create_app`; fails if `GET /status` or `PUT /setpoint` is absent |
| `test-stubs` | `build/stubs/test_req_<nnn>.py` for requirements without a req-tagged test |
| `sbom` | `build/reports/sbom.json` in CycloneDX JSON, normalized and sorted |

Generated files contain no timestamps, so regenerating unchanged inputs produces
byte-identical output.

### Test and requirements coverage

`pytest` writes `build/reports/junit.xml`, `build/reports/coverage.xml`,
`build/htmlcov/`, and, through the repository pytest plugin,
`build/reports/req_results.json`. The latter maps each requirement ID to the
node IDs, outcomes (`passed`, `failed`, `skipped`), and durations of its
req-tagged tests.

`mbse reqcov` (or `make reqcov`) reads those results and computes coverage for
approved requirements: a requirement is covered when at least one of its
req-tagged tests passes. It writes `build/reports/reqcov.json` and prints
`requirements coverage: X% (covered/total)`. The default gate is 90%; override
it with `mbse reqcov --threshold FLOAT`. A custom results file can be supplied
with `mbse reqcov --results PATH`. Running below the threshold exits non-zero.

### Security

`mbse security` runs the available scanners and always writes
`build/reports/security.json` and `build/reports/security.sarif` (SARIF 2.1.0).
Each tool reports one of `passed`, `failed`, `unavailable`, or `error`.

| Tool | Scope |
|---|---|
| gitleaks | secret detection, with a Python fallback over working-tree files when gitleaks is unavailable |
| bandit | Python security issues in `src` and `pipeline/mbse` |
| semgrep | static analysis |
| pip-audit | known vulnerabilities in installed dependencies |
| trivy | filesystem/container scan |
| checkov | infrastructure-as-code under `infra/` |

`check_security_requirements` reports `SEC-001` for each approved requirement of
type `security` that has no req-tagged test. The gate fails on any gitleaks
finding, high-severity bandit or semgrep findings, any pip-audit vulnerability,
critical trivy findings, or high-severity checkov findings; `mbse security` exits
non-zero when the gate fails.

## Impact analysis

`mbse impact` compares two revisions and determines which requirements, model
elements, code modules, and tests a change touches. It defaults to
`--base origin/main --head HEAD`; override either revision explicitly:

```bash
mbse impact --base origin/main --head HEAD      # default
mbse impact --base HEAD~1 --head HEAD
make impact BASE=origin/main HEAD=HEAD           # same through make
```

Changed files come from `git diff --name-only <base>...<head>`, falling back to
the two-dot form when the merge-base form fails. If Git is unavailable or the
revision is unknown the list is empty and the command still reports. Files are
mapped to digital-thread nodes by exact path: `requirements/*.yaml` to the
matching `Requirement`, `models/system.yaml` to every `ModelElement`,
`src/**/*.py` to its `CodeModule`, and `tests/**/*.py` to the `Test` nodes
defined in that file.

The graph is read from `digital_thread/thread.json` when present and built in
memory otherwise. Traversal follows the logical dependency direction
(`DERIVES_FROM`, `SATISFIES`, `IMPLEMENTS`, `VERIFIES`, `EXERCISES`, and
`RESULT_OF` edges are stored reverse of that direction): downstream from changed
requirements, model elements, and code reaches the artifacts they affect, and
upstream from changed code and tests reaches the requirements they implement or
verify. A breadth-first walk records each reached node with its depth.

### Classifications

| Bucket | Contents |
|---|---|
| `directly_changed` | Nodes whose `path` is one of the changed files |
| `needs_retest` | Tests downstream of a changed requirement, model element, or code module, plus directly changed tests |
| `needs_review` | Model elements downstream of changed requirements; requirements upstream of changed code or tests; requirement children downstream of a changed requirement |
| `impacted` | Remaining reached requirements, model elements, and code modules |

Every entry records `id`, `type`, `path`, and human-readable `reasons`; the
report also carries the sorted changed files, the sorted direct and affected
requirement IDs, and summary counts.

### Risk

| Level | Criteria |
|---|---|
| high | A directly or indirectly affected requirement has type `safety` or `security`, or more than eight tests need re-running |
| medium | More than three changed files, or more than ten affected artifacts |
| low | Everything else |

### Reports

`mbse impact` writes `build/reports/impact.json` (the machine-readable report
above) and `build/reports/impact.md` (summary, risk table, one table per
classification, changed-file list, then the contents of `rtm_diff.md` and
`thread_diff.md` when those files exist). `build/reports/rtm_diff.md` records
the traceability-matrix difference against the base revision: the current RTM is
generated with `mbse trace rtm`, the base revision's requirements, model, source,
and tests are reconstructed with `git show <base>:<path>`, and rows keyed by
requirement ID are compared as added, removed, or changed. If Git cannot provide
the base tree the file contains an "unavailable" note instead. Generated files
contain no timestamps.

The command prints a summary, the risk level, and the written paths. It exits
non-zero only when analysis or report writing fails, so an empty diff is not an
error.

## Selective tests

`mbse.select_tests` reads `build/reports/impact.json` and prints the
`needs_retest` test IDs on one line, space-separated and sorted; it prints
nothing when there is no report or none are selected. `make test-selective`
runs exactly those IDs through pytest, or prints `No tests selected` and runs
nothing, which shortens local and pull-request feedback to the affected tests.

## Reporting and site

`mbse report` (or `make report`) aggregates the latest reports into a single
pipeline status. It recomputes validation, traceability, and requirement
coverage from the source artifacts and reads `junit.xml`, `coverage.xml`,
`security.json`, and `impact.json` when present; missing reports degrade to zeros
or `not-run`.

`build/reports/summary.json` contains:

| Key | Contents |
|---|---|
| `status` | `pass` when validation has no errors, no test failed, and the security gate did not fail; otherwise `fail` |
| `validation` | requirement count, errors, warnings, and quality score |
| `traceability` | traceability and verification coverage |
| `tests` | total, passed, failed, skipped, and requirements coverage |
| `coverage` | line coverage percent |
| `security` | gate status, finding counts per severity, and the scanners that ran |
| `impact` | risk, changed-file count, and per-classification counts, or `{"status": "not-run"}` |
| `thread` | node and edge counts plus added, removed, modified, and stale counts parsed from `build/reports/thread_diff.md` |

`build/reports/summary.md` starts with a shields.io pass/fail badge, then has one
table per section and links to each report under `reports/`.

The command also writes the generated site pages
`docs/generated/summary.md`, `tests.md`, `security.md`, `impact.md`, and
`metrics.md`, with current pipeline counts and links `../reports/<file>`; DORA
metrics are produced separately by `mbse metrics` (see
[Metrics and feedback](#metrics-and-feedback)). Finally every file in
`build/reports/` is
copied to `docs/reports/`, overwriting stale copies. Output is deterministic and
contains no timestamps. The command prints the overall status and the written
paths.

The Pages workflow (`.github/workflows/pages.yml`) runs on pushes to `main` and
on manual dispatch with read/write permission for Pages: it checks out the
repository, installs the package, updates the thread, and runs validation,
traceability, requirement coverage, pytest, and security, then runs `mbse
impact` and `mbse report` with `continue-on-error` so reports are still produced
when a gate fails. It builds the site with `mkdocs build --strict`, uploads
`build/reports/` as a 30-day artifact, and deploys `site/` through the GitHub
Pages actions. The `pr-impact.yml` workflow runs the same impact analysis on
pull requests against the base branch and posts `build/reports/impact.md` as a
single sticky PR comment, alongside the impact and RTM-diff artifacts.

## Baselines

A baseline freezes the state of the digital thread at a release boundary. It
records content hashes rather than copies, so it is small, deterministic, and
reviewable in a pull request.

```bash
mbse baseline freeze v1.0.0          # write baselines/baseline-v1.0.0.json
mbse baseline diff v1.0.0 v1.1.0     # compare two frozen baselines
```

`mbse baseline freeze VERSION` writes `baselines/baseline-<VERSION>.json` and
prints the path. The payload has sorted keys and no timestamps:

| Key | Contents |
|---|---|
| `version` | The requested baseline name, for example `v1.0.0` |
| `artifacts` | SHA-256 hash per tracked file under `requirements/`, `models/`, `src/**/*.py`, and `tests/**/*.py`, keyed by repository-relative path |
| `rtm` | The current requirement traceability matrix rows from `build/reports/rtm.csv`, sorted by requirement ID |
| `thread` | The current digital-thread snapshot from `digital_thread/thread.json`, including every node hash |

`mbse baseline diff OLD NEW` loads both files, compares artifacts, RTM rows
keyed by requirement ID, and thread nodes keyed by node ID, and reports added,
removed, and changed entries for each. It writes
`build/reports/baseline_diff.json` and `build/reports/baseline_diff.md`, then
prints the artifact, RTM, and thread change counts with both paths. A missing
baseline is a `ClickException`, so the command exits 1 instead of producing a
partial comparison.

Typical workflow: freeze `v1.0.0` when the first release is green, develop on a
branch, then freeze `v1.1.0` on the next release tag and run
`mbse baseline diff v1.0.0 v1.1.0` to review exactly which requirements, model
elements, code files, tests, and thread nodes moved. Generated diff reports
contain no timestamps and are byte-identical for unchanged baselines.

## Release workflow

`.github/workflows/release.yml` runs on any pushed `v*` tag (and manually through
`workflow_dispatch` with a `version` input). It is a full release pipeline, not
just packaging:

1. Check out the repository with full history.
2. Install the project and run `mbse validate all`, `mbse trace check`, `pytest`,
   and `mbse security`; any failure stops the release.
3. Run `mbse thread update` so the release's thread snapshot includes the tagged
   commit.
4. Run `mbse baseline freeze "$VERSION"` to write
   `baselines/baseline-$VERSION.json`.
5. Generate the changelog with
   `mbse changelog --version "$VERSION" --output "CHANGELOG-$VERSION.md"`. The
   release uses the built-in Python generator, which is the documented fallback
   when `git-cliff` is unavailable.
6. Upload the release assets as a workflow artifact and create a GitHub Release
   with `softprops/action-gh-release`, failing if an expected asset is missing.

The GitHub Release carries these assets:

| Asset | Contents |
|---|---|
| `baselines/baseline-<version>.json` | Frozen artifact hashes, RTM, and thread snapshot |
| `CHANGELOG-<version>.md` | Conventional-commit changelog for the release |
| `build/reports/rtm.csv` | Requirement traceability matrix |
| `build/reports/sbom.json` | CycloneDX software bill of materials |
| `build/reports/summary.json` | Aggregated pipeline status |
| `digital_thread/thread.json` | Digital-thread snapshot at the tag |

The changelog generator groups commits by conventional type (`feat`, `fix`,
`perf`, `refactor`, `docs`, `test`, `build`, `ci`, `chore`, `style`, `revert`)
in a fixed order, lists each subject with its short SHA, appends referenced
`REQ-nnn` identifiers, and covers the range from the previous `v*` tag to
`HEAD` (or the last 100 commits when there is no previous tag).
`mbse changelog --version VERSION --output PATH` writes to `PATH`, defaulting to
`build/reports/changelog.md`. `git-cliff` is not required: the repository uses
the Python generator directly, and the decision record explains why.

## Conventional commits

`mbse commits check` validates commit subjects in a revision range:

```bash
mbse commits check                              # default HEAD~1..HEAD
mbse commits check --range origin/main..HEAD
mbse commits check --range origin/main..HEAD --strict
```

| Rule | Check |
|---|---|
| `CC-001` | The subject matches `type(scope): summary`, with `type` in the conventional set |
| `CC-002` | A commit touching `requirements/`, `models/`, or `src/` mentions a `REQ-nnn` identifier in its subject or body |

Findings print as `{path}: {rule} {severity}: {message}`, where the path is the
short commit SHA. Without `--strict` the findings are warnings and the command
exits 0; with `--strict` they are errors and any finding exits 1. CI runs the
non-strict check on every push and pull request. Merge commits and commits that
touch no traced artifacts are still checked by `CC-001`; commits that touch no
traced artifact skip `CC-002`.

## CI pipeline and required checks

`.github/workflows/ci.yml` runs on pushes and pull requests that touch
requirements, models, source, tests, the pipeline, infrastructure, workflows,
scripts, or the project configuration (`pyproject.toml`, `conftest.py`,
`Makefile`), following ADR-022.
Its jobs form a directed acyclic graph:

```mermaid
flowchart TD
    L[lint-validate<br/>pre-commit, validate all, commits check] --> T[trace-check]
    L --> G[generate]
    L --> X[test<br/>pytest + reqcov]
    L --> S[security]
    T --> I[impact]
    X --> I
    X --> TH[thread-update]
    S --> TH
    G --> TH
    L --> R[report]
    T --> R
    G --> R
    X --> R
    S --> R
    TH --> R
    I --> R
```

Deployment is not part of this workflow: when CI finishes green on `main`, it
triggers the separate `deploy-staging.yml` workflow (RF-20, ADR-020).

| Job | Checks |
|---|---|
| `lint-validate` | `pre-commit run --all-files`, `mbse validate all`, `mbse commits check` |
| `trace-check` | `mbse trace check` |
| `generate` | `mbse generate all`; uploads generated docs, diagrams, stubs, OpenAPI, and SBOM |
| `test` | `pytest`, then `mbse reqcov` |
| `security` | `mbse security` gate plus SARIF reports |
| `thread-update` | `mbse thread update`; uploads the thread snapshot and diff |
| `impact` | `mbse impact --base origin/<base> --head HEAD` on PRs, `HEAD~1` on pushes |
| `report` | Downloads every report artifact and runs `mbse report` |

These jobs are the required status checks for branch protection: a pull request
must pass lint/validate, traceability, generation, tests with requirement
coverage, security, impact analysis, and the aggregate report before merging.
The `report` job has `if: always()` and uses `continue-on-error` downloads so it
still writes `summary.json`, `summary.md`, generated site pages, and artifact
copies when an upstream gate failed; the upstream job failures remain visible in
the workflow.

Related workflows:

| Workflow | Trigger | Purpose |
|---|---|---|
| `security.yml` | Pull requests and pushes to `main` | Gitleaks, Bandit and Semgrep SARIF, pip-audit with CycloneDX SBOM, Trivy filesystem scan |
| `pages.yml` | Pushes to `main`, manual dispatch | Rebuild reports and the MkDocs site, deploy GitHub Pages |
| `pr-impact.yml` | Pull requests | Post or update one sticky impact comment and upload impact artifacts |
| `thread.yml` | Pushes to `main`, manual dispatch | Persist thread history to the orphan `digital-thread` branch |
| `release.yml` | `v*` tags, manual dispatch | Full release pipeline, baseline, changelog, GitHub Release |
| `deploy-staging.yml` | CI completed green on `main`, manual dispatch | Build, scan, and deploy the staging stack of the validated commit; rollback is separate |
| `rollback.yml` | Manual dispatch | Redeploy a previous image tag and re-run smoke tests |

## Staging deployment and rollback

Staging delivery is Docker-based. `infra/Dockerfile` builds the Smart Thermostat
API, and `infra/docker-compose.staging.yml` runs it with a health check against
`GET /status` on port 8000. Prometheus and Grafana are optional `monitoring`
profile services and are not part of the deploy gate.

`.github/workflows/deploy-staging.yml` runs with the `staging` environment when
the CI workflow completes on `main`, and only if that run succeeded (RF-20,
ADR-020); it deploys the exact commit that CI validated
(`workflow_run.head_sha`). It can also be started by manual dispatch:

1. Build the image from `infra/Dockerfile` and push it to GHCR tagged with the
   commit SHA.
2. Scan that exact image with Trivy and fail on CRITICAL vulnerabilities.
3. Pull the scanned image, tag it locally, and start the Compose stack with
   `--no-build --remove-orphans`.
4. Wait for `http://127.0.0.1:8000/status` to answer.
5. Run `scripts/smoke_test.py`, which checks `GET /status`, rejects an
   unauthenticated `PUT /setpoint`, validates setpoint range handling, and
   measures 100 `GET /status` requests to assert a p95 latency under 100 ms
   (the REQ-013 performance threshold).
6. Collect container logs into `build/reports/staging-compose.log` and upload
   them, then run `mbse thread update` with `DEPLOY_ENVIRONMENT=staging` and
   `DEPLOY_IMAGE_TAG=<sha>`.

The deployment metadata creates a `Deployment` node in the digital thread and a
`DEPLOYED_AS` edge from the commit to that node; the snapshot metadata records
the environment and image tag. The `production` job in the same workflow is a
placeholder behind the `production` environment, so it waits for an explicit
manual approval and does not deploy automatically.

To roll back, run the `Rollback` workflow manually with the previous commit SHA
as `image_tag` and the target `environment`. It pulls
`ghcr.io/<owner>/<repo>:<tag>`, retags it for Compose, recreates the services,
waits for health, repeats the smoke suite including the p95 check, and uploads
`build/reports/rollback-compose.log`. Because images are immutable and tagged
by SHA, rollback never rebuilds code.

## Metrics and feedback

`mbse metrics` writes `build/reports/metrics.json` and prints the DORA
deployment frequency, lead-time median, change failure rate, MTTR, test totals,
coverage, and the metrics path. The command is read-only and degrades a missing
git repository or report to zeros instead of failing; output is deterministic
and contains no timestamps. The command exits 0 for both complete and partial
metrics so it can run on machines without git history.

### DORA metrics

| Metric | Definition and source |
|---|---|
| Deployment frequency | `v*` tags created in the trailing 30 days, reported as releases and per-week rate |
| Lead time for changes | Median hours from commit to the latest release tag; without tags, median hours from commits in the last 30 days to now |
| Change failure rate | Failed reports divided by recorded `pass`/`fail` runs in `build/reports/pipeline_runs.json` |
| Mean time to restore | Mean hours between `opened` and `restored` timestamps in `build/reports/incidents.json` |

All four are derived from local git history and report files, so no GitHub API
token is required. A GitHub API client is optional and only enriches the data;
the committed pipeline is offline-capable by design.

### Pipeline metrics

`metrics.json` also carries the `pipeline` section (`tests_total`,
`tests_passed`, `tests_failed`, `flaky_tests` from `build/reports/flaky.json`,
and `coverage_percent` from `coverage.xml`) and a `stages` array read from
`build/reports/timings.json`. `source` is `git` and `status` is `ok`, or
`partial` when git is unavailable. The report page `docs/generated/summary.md`
links the current metrics alongside the other reports.

### Latency feedback loop

`scripts/feedback.py` closes the loop between deployed latency and REQ-013:

```bash
python scripts/feedback.py --observed-p95-ms 120
python scripts/feedback.py --observed-p95-ms 120 --apply
```

It reads the REQ-013 threshold from the requirements, compares the observed p95
`GET /status` latency, writes `build/reports/feedback.json`, and exits 1 when
the threshold is violated. With `--apply`, a violation opens or updates a GitHub
issue through the `gh` CLI (using the token available in CI); when `gh` is
missing, unauthenticated, or offline, the issue action is reported as `skipped`
with a reason instead of failing the measurement. The same p95 check is
enforced in staging and after a rollback.

## Digital thread

The digital thread is a deterministic graph that connects every engineering and
delivery artifact. `mbse thread build` snapshots the repository into
`digital_thread/thread.json` and renders the graph; `mbse thread update` is the
incremental variant that also diffs against the previous snapshot, marks stale
downstream artifacts, and writes a history entry.

### Graph model

Node identifiers are stable: requirement `REQ-003`, model element
`BLK-controller`, code module path `src/thermostat/controller.py`, test
`tests/unit/test_controller.py::test_x` (class tests use
`file::Class::test`), test result `RESULT:<test id>`, report path
`build/reports/rtm.md`, a Git commit SHA (or `local` when Git is unavailable),
and release `release-<model version>`.

| Node type | Represents |
|---|---|
| `Requirement` | A requirement loaded from `requirements/*.yaml`, with title, type, status, priority, verification, and parent attributes |
| `ModelElement` | A block or element from `models/system.yaml`, with kind, name, satisfies, and allocated_to attributes |
| `CodeModule` | Every `src/**/*.py` file; its `implements` attribute lists the requirement IDs tagged in the file |
| `Test` | Every requirement-tagged test discovered by an AST walk over `tests/**/*.py` |
| `TestResult` | The recorded outcome and duration for a test, from `build/reports/req_results.json` or `junit.xml` |
| `Report` | Existing reports among `rtm.csv`, `rtm.md`, `rtm.html`, `req_quality.json`, `junit.xml`, `coverage.xml`, `reqcov.json`, `security.json`, `security.sarif`, `sbom.json`, and `thread_diff.md` |
| `Commit` | A Git commit that last changed an upstream artifact, with author, message, and short SHA |
| `Release` | `release-<model version>`, linked to the commits included in it |

Edges are directed from upstream to downstream:

| Edge type | Direction |
|---|---|
| `DERIVES_FROM` | Requirement → parent Requirement |
| `SATISFIES` | ModelElement → Requirement |
| `ALLOCATED_TO` | ModelElement → CodeModule |
| `IMPLEMENTS` | CodeModule → Requirement |
| `VERIFIES` | Test → Requirement |
| `EXERCISES` | Test → CodeModule that implements a verified requirement |
| `RESULT_OF` | TestResult → Test |
| `CHANGED_IN` | Requirement, ModelElement, CodeModule, or Test → Commit |
| `INCLUDED_IN` | Commit → Release |

Nodes are sorted by type and ID, edges by source, target, and type, and
attributes are serialized with sorted keys. Metadata (commit, author, branch,
workflow run, and tool versions) is the only place where timestamps appear, so
an unchanged repository produces byte-identical graph output.

### Commands

```bash
mbse thread build                              # full snapshot + visualizations
mbse thread update                             # snapshot, diff, staleness, history
mbse thread query --downstream REQ-003         # nodes reachable downstream
mbse thread query --upstream tests/unit/test_controller.py::test_x
mbse thread query --why-failed RESULT:tests/unit/test_controller.py::test_x
mbse thread query --history src/thermostat/controller.py
mbse thread query --downstream REQ-003 --json  # machine-readable output
```

`mbse thread query` requires exactly one of `--upstream`, `--downstream`,
`--why-failed`, or `--history`. Neighbour queries print one `type id` line per
node (test results also print their outcome) and exclude the start node.
`--why-failed` reports the test outcome together with its verified requirements
and exercised code modules. `--history` prints `commit subject` from
`git log --follow`. An unknown node or a missing option exits non-zero.

### Staleness

For each upstream → downstream edge, `mbse thread update` compares hashes with
the previous snapshot. When an upstream artifact changed but the downstream
`Test`, `CodeModule`, or `TestResult` did not, the downstream node is flagged
with `stale: true`; a stale test propagates the flag to its `TestResult`. Stale
node IDs are returned sorted and listed in the diff report, and clear once the
downstream artifact is updated. The first run, with no previous snapshot,
reports no stale nodes.

Snapshots live at `digital_thread/thread.json` (current) and
`digital_thread/history/<sha>.json` (one per commit, or `local` without Git).
Diffs are written to `build/reports/thread_diff.md` with Added, Removed, and
Modified nodes, Added and Removed edges, and Stale nodes; empty sections show
`-`.

### Visualizations

`mbse thread build` writes the GraphML model to
`build/reports/thread.graphml`, the deterministic DOT description to
`build/reports/thread.dot`, and, when Graphviz `dot` is installed,
`build/reports/thread.svg`. It also generates `docs/thread.html` (a
self-contained D3 v7 force-directed view with a type legend) and `docs/thread.md`
(the MkDocs page that embeds it); the navigation entry for this page is declared
in `mkdocs.yml` but the pages themselves are generated, not edited by hand.

### CI persistence

The thread workflow runs on pushes to `main` and on manual dispatch. It checks
out with full history, installs the package, runs `mbse thread update`, uploads
the `digital_thread/` directory as a workflow artifact, and publishes it to the
orphan `digital-thread` branch with a bot commit and a force push. The branch is
the durable, inspectable history channel; the artifact is the per-run copy.

## Pipeline requirements and ADR cross-check

The pipeline's own requirements live in `pipeline_requirements/`, one YAML file
per requirement (`RF-nn` functional, `RNF-nn` non-functional), validated by
`models/schema/pipeline_requirement.schema.json`. Each file records the
requirement text, its module, the verification method and criterion, the ADRs
it relies on (`adr_refs`), the evidence that verifies it, and its compliance
(`met`, `partial`, `not_met`, or `not_demonstrated`, with the pending `change`).

Every ADR in `docs/decisions.md` ends with a `Related requirements:` line, so
the links can be checked in both directions:

```bash
mbse validate pipeline           # also part of `mbse validate all`
mbse generate pipeline-reqs      # docs/generated/pipeline_requirements.md
```

| Rule | Check |
|---|---|
| `PRQ-001` | The file conforms to the pipeline requirement schema |
| `PRQ-002` | The ID matches `RF-nn`/`RNF-nn`, the file name, and is unique |
| `PRQ-003` | Every cited ADR exists in `docs/decisions.md` |
| `PRQ-004` | Every cited ADR lists the requirement back |
| `PRQ-005` | Every requirement an ADR lists exists and cites that ADR |
| `PRQ-006` | Every evidence path exists |
| `PRQ-007` | Warning: an ADR without a `Related requirements:` line |
| `PRQ-008` | Warning: a requirement that is not met or not yet demonstrated |

Errors fail the run; warnings keep pending work visible without blocking it.

## Make targets

```bash
make validate        # mbse validate all
make trace           # mbse trace check
make test            # python -m pytest
make test-selective  # pytest with the IDs selected by the impact report
make reqcov          # mbse reqcov
make security        # mbse security
make thread          # mbse thread update
make impact          # mbse impact --base $(BASE) --head $(HEAD)
make report          # mbse report
make gen             # mbse generate all
make site            # generate, metrics, impact, thread, report, then strict MkDocs build
```

The site is built from this `docs/` tree; its navigation includes the generated
requirements, architecture, RTM, tests, security, impact, metrics, summary, and
digital-thread pages. `make gen` writes the first three; `make impact` produces
the impact and RTM-diff reports; and `make thread` produces the thread-diff
report as well as `docs/thread.md` and `docs/thread.html`. `make report` writes
the next five generated pages and copies `build/reports/` to `docs/reports/`.
`make site` runs these steps in order before `mkdocs build --strict`, so all
navigation targets exist. If `origin/main` is unavailable, pass another base,
for example `make site BASE=HEAD~1`.
