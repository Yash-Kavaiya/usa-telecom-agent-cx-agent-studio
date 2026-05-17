#!/usr/bin/env bash
# Local CI test runner using Docker — mirrors what cxas local-test does.
#
# Usage:
#   ./run_tests_docker.sh [agent_dir] [project_id] [location]
#
# Defaults:
#   agent_dir  = usa-telecom-agent/cxas_app/USA_Telecom_Agent
#   project_id = gen-ai-guru-gdg-pune
#   location   = us
#
# Requirements:
#   - Docker installed and running
#   - GCP credentials: either GOOGLE_APPLICATION_CREDENTIALS env var or
#     gcloud application-default credentials (~/.config/gcloud/application_default_credentials.json)
#
# Example:
#   ./run_tests_docker.sh
#   ./run_tests_docker.sh usa-telecom-agent/cxas_app/USA_Telecom_Agent my-project us

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

AGENT_DIR="${1:-usa-telecom-agent/cxas_app/USA_Telecom_Agent}"
PROJECT_ID="${2:-gen-ai-guru-gdg-pune}"
LOCATION="${3:-us}"

AGENT_ABS="${SCRIPT_DIR}/${AGENT_DIR}"

# ── Resolve GCP credentials ──────────────────────────────────────────────────
if [[ -n "${GOOGLE_APPLICATION_CREDENTIALS:-}" ]]; then
  ADC_FILE="$GOOGLE_APPLICATION_CREDENTIALS"
elif [[ -f "$HOME/.config/gcloud/application_default_credentials.json" ]]; then
  ADC_FILE="$HOME/.config/gcloud/application_default_credentials.json"
else
  echo "ERROR: No GCP credentials found."
  echo "Run: gcloud auth application-default login"
  exit 1
fi

# ── Download CLI wheel into agent dir (Dockerfile COPY needs it) ─────────────
echo "Downloading cxas-scrapi CLI wheel..."
gsutil cp "gs://cxas-scrapi-github/cxas_scrapi-*.whl" "$AGENT_ABS/"

# ── Build Docker image from agent directory ──────────────────────────────────
echo "Building Docker image..."
docker build -t usa-telecom-agent-local-test "$AGENT_ABS"

# ── Run ci-test inside the container ────────────────────────────────────────
echo "Running cxas ci-test inside Docker..."
docker run --rm \
  -v "$SCRIPT_DIR":/workspace \
  -w /workspace \
  -e PROJECT_ID="$PROJECT_ID" \
  -e LOCATION="$LOCATION" \
  -e GOOGLE_CLOUD_PROJECT="$PROJECT_ID" \
  -e GOOGLE_APPLICATION_CREDENTIALS=/workspace/adc.json \
  -v "$ADC_FILE":/workspace/adc.json:ro \
  usa-telecom-agent-local-test \
    ci-test \
      --app-dir "$AGENT_DIR" \
      --project_id "$PROJECT_ID" \
      --location "$LOCATION" \
      --display_name "[Local] USA_Telecom_Agent"

# ── Clean up downloaded wheel ────────────────────────────────────────────────
rm -f "$AGENT_ABS"/cxas_scrapi-*.whl
echo "Done."
