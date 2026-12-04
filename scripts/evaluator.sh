#!/usr/bin/env bash
# One-command evaluator entry point for the digital-thread-validator pipeline.
#
# Runs, in order, a clean from-scratch flow:
#   1. setup: ensure .venv exists and install the project with dev extras
#   2. validate + trace: mbse validate all and mbse trace check
#   3. tests: pytest
#   4. documentation: generate, metrics, impact, thread, report, strict MkDocs build
#   5. deployment: docker build of infra/Dockerfile and docker compose up -d --no-build
#   6. application startup: wait for GET /status
#   7. smoke checks: scripts/smoke_test.py against the deployed service
#   8. teardown: docker compose down (via trap on exit)
#
# Usage:
#   scripts/evaluator.sh
#
# Required on PATH:
#   python3/python, docker (for the deployment stage)
#
# Optional:
#   THERMOSTAT_API_TOKEN (default: dev-token)
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

export THERMOSTAT_API_TOKEN="${THERMOSTAT_API_TOKEN:-dev-token}"
PYTHON="${PYTHON:-.venv/bin/python}"
MBSE="${MBSE:-.venv/bin/mbse}"
MKDOCS="${MKDOCS:-.venv/bin/mkdocs}"
COMPOSE="docker compose -f infra/docker-compose.staging.yml"
IMAGE_TAG="evaluator"
IMAGE_NAME="digital-thread-validator:${IMAGE_TAG}"
BASE_URL="http://127.0.0.1:8000"

PASS=0
FAIL=0

cleanup() {
    if [[ "${DEPLOYED:-0}" == "1" ]]; then
        printf '\n=== Teardown ===\n'
        docker compose -f infra/docker-compose.staging.yml down || true
    fi
}
trap cleanup EXIT

pass() {
    printf 'PASS  %s\n' "$*"
    PASS=$((PASS + 1))
}

fail() {
    printf 'FAIL  %s\n' "$*" >&2
    FAIL=$((FAIL + 1))
}

section() {
    printf '\n=== %s ===\n' "$*"
}

die() {
    printf 'ERROR: %s\n' "$*" >&2
    exit 1
}

wait_for_status() {
    local attempts="${1:-60}"
    local delay="${2:-2}"
    local i
    for ((i = 1; i <= attempts; i++)); do
        if curl -fsS "$BASE_URL/status" >/dev/null 2>&1; then
            return 0
        fi
        sleep "$delay"
    done
    return 1
}

section "Setup"
if [[ ! -x .venv/bin/python ]]; then
    printf 'Creating .venv\n'
    python3 -m venv .venv
fi
"$PYTHON" -m pip install -e '.[dev]'
pass "Setup (.venv ready)"

section "Validate and trace"
"$MBSE" validate all
"$MBSE" trace check
pass "Validate + trace"

section "Tests"
"$PYTHON" -m pytest
pass "Tests"

section "Documentation"
"$MBSE" generate all
"$MBSE" metrics
"$MBSE" impact --base "${BASE:-origin/main}" --head "${HEAD:-HEAD}"
"$MBSE" thread update
"$MBSE" report
"$MKDOCS" build --strict
pass "Documentation"

section "Deployment"
if ! command -v docker >/dev/null 2>&1; then
    printf 'ERROR: docker is required for the deployment stage but is not on PATH.\n' >&2
    exit 1
fi
if ! docker info >/dev/null 2>&1; then
    printf 'ERROR: docker daemon is not reachable; the deployment stage requires a working docker.\n' >&2
    exit 1
fi

COMPOSE_IMAGE="ghcr.io/${GITHUB_REPOSITORY:-local/digital-thread-validator}:${IMAGE_TAG}"
printf 'Building image %s\n' "$IMAGE_NAME"
docker build -f infra/Dockerfile -t "$IMAGE_NAME" .
docker tag "$IMAGE_NAME" "$COMPOSE_IMAGE"
printf 'Bringing up staging stack (no-build)\n'
DEPLOYED=1
IMAGE_TAG="$IMAGE_TAG" docker compose -f infra/docker-compose.staging.yml up -d --no-build
pass "Deployment (image built, stack started)"

section "Application startup"
if wait_for_status; then
    pass "Application startup (GET /status)"
else
    printf 'ERROR: application did not become healthy; container logs follow\n' >&2
    docker compose -f infra/docker-compose.staging.yml logs --tail=100 >&2 || true
    exit 1
fi

section "Smoke checks"
set +e
"$PYTHON" scripts/smoke_test.py --base-url "$BASE_URL" --token "$THERMOSTAT_API_TOKEN"
SMOKE_STATUS=$?
set -e
if [[ "$SMOKE_STATUS" != "0" ]]; then
    docker compose -f infra/docker-compose.staging.yml logs --tail=100 >&2 || true
    fail "Smoke checks"
    printf '\nPASS=%d FAIL=%d\n' "$PASS" "$FAIL" >&2
    exit 1
fi
pass "Smoke checks"

section "Evaluator summary"
printf 'PASS=%d FAIL=%d\n' "$PASS" "$FAIL"
exit 0
