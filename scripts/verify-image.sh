#!/usr/bin/env bash
# Verify a published image: signature first, then pull its SBOM attestation.
# Usage: scripts/verify-image.sh [image]   (default: the demo image)
set -euo pipefail

IMAGE="${1:-ghcr.io/serorromero/secure-ci-pipeline:latest}"
REPO="serorromero/secure-ci-pipeline"

echo "Verifying Cosign signature for ${IMAGE} ..."
cosign verify \
  --certificate-identity-regexp "https://github.com/${REPO}/.*" \
  --certificate-oidc-issuer "https://token.actions.githubusercontent.com" \
  "${IMAGE}" > /dev/null
echo "Signature OK: signed by a GitHub Actions workflow in ${REPO}."

echo "Fetching SBOM attestation ..."
cosign verify-attestation \
  --type spdxjson \
  --certificate-identity-regexp "https://github.com/${REPO}/.*" \
  --certificate-oidc-issuer "https://token.actions.githubusercontent.com" \
  "${IMAGE}" \
  | jq -r '.payload' | base64 -d | jq '.predicate' > sbom-from-attestation.spdx.json
echo "SBOM written to sbom-from-attestation.spdx.json"
