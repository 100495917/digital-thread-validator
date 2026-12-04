PY ?= .venv/bin/python
MBSE ?= .venv/bin/mbse
MKDOCS ?= .venv/bin/mkdocs
BASE ?= origin/main
HEAD ?= HEAD
IMAGE_TAG ?= evaluator

.PHONY: validate trace test test-selective reqcov security thread impact report gen site install clean all evaluator smoke deploy teardown

validate:
	$(MBSE) validate all

trace:
	$(MBSE) trace check

test:
	$(PY) -m pytest

reqcov:
	$(MBSE) reqcov

security:
	$(MBSE) security

test-selective:
	@ids="$$($(PY) -m mbse.select_tests)"; \
	if [ -n "$$ids" ]; then $(PY) -m pytest $$ids; else echo "No tests selected"; fi

thread:
	$(MBSE) thread update

impact:
	$(MBSE) impact --base $(BASE) --head $(HEAD)

report:
	$(MBSE) report

gen:
	$(MBSE) generate all

metrics:
	$(MBSE) metrics

site: gen
	$(MAKE) metrics
	$(MAKE) impact
	$(MAKE) thread
	$(MAKE) report
	$(MKDOCS) build --strict

install:
	@if [ ! -x .venv/bin/python ]; then python3 -m venv .venv; fi
	$(PY) -m pip install -e '.[dev]'

clean:
	rm -rf build site htmlcov .pytest_cache .ruff_cache .coverage coverage.xml
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
	find . -type d -name '*.egg-info' -prune -exec rm -rf {} +

all:
	bash scripts/evaluator.sh

evaluator: all

smoke:
	$(PY) scripts/smoke_test.py --base-url http://127.0.0.1:8000 --token "$${THERMOSTAT_API_TOKEN:-dev-token}"

deploy:
	docker build -f infra/Dockerfile -t digital-thread-validator:$(IMAGE_TAG) .
	docker tag digital-thread-validator:$(IMAGE_TAG) "ghcr.io/$${GITHUB_REPOSITORY:-local/digital-thread-validator}:$(IMAGE_TAG)"
	IMAGE_TAG=$(IMAGE_TAG) docker compose -f infra/docker-compose.staging.yml up -d --no-build
	@attempts=0; \
	until curl -fsS http://127.0.0.1:8000/status >/dev/null 2>&1; do \
		attempts=$$((attempts + 1)); \
		if [ "$$attempts" -ge 60 ]; then \
			echo "ERROR: application did not become healthy" >&2; \
			docker compose -f infra/docker-compose.staging.yml logs --tail=100 >&2 || true; \
			exit 1; \
		fi; \
		sleep 2; \
	done

teardown:
	docker compose -f infra/docker-compose.staging.yml down
