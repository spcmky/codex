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

# Create eval results directory if it doesn't exist
mkdir -p "$PROJECT_ROOT/eval_results"

docker compose -f "$PROJECT_ROOT/docker-compose.yml" run \
    --rm \
    -w /app \
    -v "$PROJECT_ROOT/eval_results:/app/eval_results" \
    backend \
    python -m codex.eval.runner $DATASET_FLAG --output /app/eval_results/eval_results.json $EXTRA_ARGS

echo ""
echo "=== Eval complete ==="
echo "Results saved to eval_results/eval_results.json"
