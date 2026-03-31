#!/usr/bin/env bash
#
# Run the Codex RAG evaluation harness in Docker.
#
# Usage:
#   bash scripts/eval.sh [--dataset path/to/dataset.json]
#   bash scripts/eval.sh --generate
#
# If no flags are provided, generates a synthetic dataset first.
#

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

DATASET_FLAG=""
EXTRA_ARGS=""

while [[ $# -gt 0 ]]; do
    case "$1" in
        --dataset)
            DATASET_FLAG="--dataset /app/$2"
            shift 2
            ;;
        --generate)
            DATASET_FLAG="--generate"
            shift
            ;;
        *)
            EXTRA_ARGS="$EXTRA_ARGS $1"
            shift
            ;;
    esac
done

# Default to --generate if no dataset flag was provided
if [[ -z "$DATASET_FLAG" ]]; then
    DATASET_FLAG="--generate"
fi

echo "=== Codex Eval Harness ==="
echo "Dataset flag: $DATASET_FLAG"

docker compose -f "$PROJECT_ROOT/docker-compose.yml" run \
    --rm \
    -w /app \
    backend \
    python -m codex.eval.runner $DATASET_FLAG --output /app/eval_results.json $EXTRA_ARGS

echo ""
echo "=== Eval complete ==="

# Copy results out if they were generated inside the container
if [[ -f "$PROJECT_ROOT/backend/eval_results.json" ]]; then
    echo "Results saved to backend/eval_results.json"
fi
