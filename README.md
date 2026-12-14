# secure-ci-pipeline

> **Portfolio demonstration project.** This is not affiliated with any employer and contains no employer code or data. It was built to showcase DevSecOps and software supply-chain security: the reusable pipeline a platform team gives every service repo so security gates are defined once, not copy-pasted.

A reusable GitHub Actions workflow that takes a service from commit to a signed, attested container image, failing the build at every stage if a check finds something:

| Stage | Tool | What it catches |
| ----- | ---- | --------------- |
| Secret scan | [gitleaks](https://github.com/gitleaks/gitleaks) | Credentials committed to git history |
| IaC / config scan | [Checkov](https://www.checkov.io/) | Insecure Terraform, Dockerfile, and workflow configuration |
| Image scan | [Trivy](https://trivy.dev/) | Fixable HIGH/CRITICAL CVEs in the built image |
| SBOM | [Syft](https://github.com/anchore/syft) | SPDX JSON inventory of everything in the image |
| Signing | [Cosign](https://docs.sigstore.dev/cosign/overview/) (keyless) | Tampering after publish; signature bound to the workflow's OIDC identity |
| Attestation | Cosign attest | The SBOM, attached to the image digest so consumers can fetch and check it |

No stage soft-fails. A gate that only warns is a gate nobody reads.

## What it demonstrates

- **Reusable workflows as a platform product** — `.github/workflows/secure-pipeline.yml` is a `workflow_call` workflow with typed inputs (image name, Dockerfile, build context, Checkov directory, Trivy severities, publish on/off). Callers get identical gates with a ~15-line workflow; see `examples/caller-workflow.yml`.
- **Shift-left, in order** — secrets and IaC are checked before anything is built, the image is scanned before anything is pushed, and publishing only happens on `main`, never from a pull request.
- **Keyless signing** — Cosign signs by digest (never by mutable tag) using the workflow's GitHub OIDC identity, so there is no private key to store, rotate, or leak. Signatures land in the public Rekor transparency log, and the pipeline verifies its own signature before finishing.
- **SBOM as an attestation, not a loose file** — Syft generates an SPDX SBOM from the exact image that was scanned; it is uploaded as a build artifact and attested to the image digest, so a consumer can pull it back with `cosign verify-attestation` (see `scripts/verify-image.sh`).
- **Least-privilege tokens** — top-level `permissions: contents: read`; only the publish job elevates to `packages: write` and `id-token: write`, the two permissions pushing and signing actually need. Inputs reach shell steps through environment variables, never string interpolation, to avoid script injection.
- **Justified scanner skips** — the Terraform scan target (`terraform/`, a hardened S3 bucket with KMS encryption, versioning, public-access block, lifecycle rules, and access logging) carries inline Checkov skips with written reasons (no cross-region replication, no event notifications in a demo, and the access-log bucket does not log to itself). Skips are explicit and reviewed in code, not hidden in a global config.
- **This repo eats its own cooking** — its CI calls the reusable pipeline on a small standard-library Python demo service (`app/`), publishing `ghcr.io/serorromero/secure-ci-pipeline` on pushes to `main`.

## Quickstart

Run the offline checks (unit tests plus workflow/Dockerfile validation):

```bash
make check        # needs python3 and PyYAML (pip install pyyaml)
```

Build and run the demo service:

```bash
make run          # docker build + run on :8080
curl localhost:8080/healthz
```

Run the same gates CI runs, locally (needs gitleaks, checkov, trivy, docker):

```bash
make scan
```

Verify the published image's signature and pull its SBOM attestation
(needs cosign and jq):

```bash
scripts/verify-image.sh
```

## Adopt it in another repo

Copy `examples/caller-workflow.yml` to `.github/workflows/ci.yml` in the
calling repo and set `image-name`. In real use, pin the reusable workflow to
a full commit SHA rather than `@main`, so the pipeline cannot change under
the caller without a reviewed bump — the same reason the Trivy action in the
pipeline itself is pinned by SHA.

## Layout

```
.github/workflows/secure-pipeline.yml  The reusable pipeline (workflow_call)
.github/workflows/ci.yml               This repo's CI: tests + the pipeline
examples/caller-workflow.yml           How another repo adopts the pipeline
app/                                   Demo service (Python stdlib) + unit tests
Dockerfile                             Pinned Alpine base, non-root, healthcheck
terraform/                             Hardened S3 bucket: the Checkov scan target
scripts/verify-image.sh                Verify signature, fetch SBOM attestation
tests/validate.py                      Offline structure + honesty validation
docs/pipeline.md                       Stage-by-stage design notes and trade-offs
Makefile                               test / validate / build / scan / run
```
