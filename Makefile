.PHONY: test validate check build scan run

test:
	cd app && python3 -m unittest discover -v

validate:
	python3 tests/validate.py

check: test validate

build:
	docker build -t secure-ci-pipeline:local .

# Local equivalents of the CI gates (install gitleaks, checkov, trivy first).
scan: build
	gitleaks detect --no-git --source . --redact
	checkov --directory . --framework terraform,dockerfile,github_actions
	trivy image --severity CRITICAL,HIGH --ignore-unfixed --exit-code 1 secure-ci-pipeline:local

run: build
	docker run --rm -p 8080:8080 secure-ci-pipeline:local
