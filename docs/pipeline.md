# Pipeline design notes

Why each stage exists, what it deliberately does not do, and the trade-offs
behind the defaults.

## Order matters

Secret and IaC scans run first, in parallel, before any image exists. They
are cheap, they need no build, and a leaked credential or a public S3 bucket
should fail in seconds, not after a ten-minute build. The image stages are
sequential because each consumes the previous stage's output: build, scan
the built bytes, inventory the built bytes (SBOM), then publish and sign the
digest of those same bytes.

## Fail closed

Every gate exits non-zero on findings; there is no `soft_fail` or
`continue-on-error` anywhere. The two deliberate relaxations, both visible
in the workflow file:

- Trivy runs with `ignore-unfixed: true`. A CVE with no available fix cannot
  be actioned by the developer who tripped it, and blocking on it trains
  teams to bypass the gate. Fixable HIGH/CRITICAL findings still block.
- Checkov skips live inline in the Terraform, next to the resource, with a
  written justification. A global skip list in a config file is where
  findings go to be forgotten; an inline skip is reviewed in the same diff
  as the resource it excuses.

## Signing by digest, keyless

Tags are mutable pointers; digests are content addresses. The pipeline signs
`image@sha256:...`, so the signature covers exactly what Trivy scanned and
Syft inventoried. Keyless signing (Sigstore Fulcio + Rekor) binds the
signature to the GitHub Actions OIDC identity instead of a stored private
key: nothing to leak from a secrets store, and verification checks *which
workflow in which repo* signed, which is the question a consumer actually
asks. The pipeline verifies its own signature as the last step, so a broken
signing setup fails the release rather than shipping an unverifiable image.

## SBOM as attestation

An SBOM uploaded only as a CI artifact is lost when artifacts expire and is
disconnected from the image it describes. Attesting it to the digest keeps
the inventory with the artifact for its whole life: anyone pulling the image
can fetch the SBOM with `cosign verify-attestation` and check it against
their own policy (for example, "no GPL-3.0 packages" or "no package with a
known-exploited CVE") at deploy time, in admission control, or during an
incident when a new CVE drops and the question is "which images contain
this package?".

## Least privilege

The workflow token starts at `contents: read`. Only the publish job gets
`packages: write` (push to GHCR) and `id-token: write` (OIDC for keyless
signing), and callers must grant those explicitly, so adopting the pipeline
never silently widens a repo's token. Publishing is an opt-in boolean input
that this repo's CI only sets on pushes to `main`; pull requests, including
from forks, build and scan but cannot push or sign.

Workflow inputs reach shell steps through `env:`, never interpolated into
`run:` strings, so a crafted input value cannot inject shell commands.
Third-party actions are version-pinned, and the Trivy action is pinned by
full commit SHA; pinning every action by SHA (with Dependabot keeping the
pins fresh) is the natural next hardening step.

## What this demo leaves out

- **Provenance attestation (SLSA)** — `actions/attest-build-provenance`
  would add build provenance alongside the SBOM attestation; omitted to keep
  the demo readable, it is a small addition.
- **SARIF upload to code scanning** — findings currently fail the job and
  appear in logs; uploading Trivy/Checkov SARIF would surface them in the
  Security tab with history.
- **Dependency scanning of app code** — the demo service is standard-library
  only, so there is nothing to scan; a real service would add a lockfile
  scan (Trivy fs or Dependabot) next to the image scan.
