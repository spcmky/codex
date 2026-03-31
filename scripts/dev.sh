#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

usage() {
    echo "Usage: $(basename "$0") [OPTIONS]"
    echo ""
    echo "Start the Codex development environment via Docker Compose."
    echo ""
    echo "Options:"
    echo "  -f, --full      Start all services including frontend (default: backend + chroma only)"
    echo "  -d, --detach    Run in detached mode"
    echo "  -h, --help      Show this help message"
    echo ""
    echo "Examples:"
    echo "  $(basename "$0")           # Backend + Chroma with hot reload"
    echo "  $(basename "$0") --full    # Full stack including frontend"
    echo "  $(basename "$0") -d        # Detached mode"
}

SERVICES="backend chroma"
COMPOSE_FLAGS="--build"

while [[ $# -gt 0 ]]; do
    case $1 in
        -f|--full)
            SERVICES=""
            shift
            ;;
        -d|--detach)
            COMPOSE_FLAGS="${COMPOSE_FLAGS} -d"
            shift
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            echo "Error: Unknown option $1" >&2
            usage >&2
            exit 1
            ;;
    esac
done

cd "$PROJECT_ROOT"

if [ ! -f .env ]; then
    echo "Warning: .env file not found. Copy .env.example and set CODEX_ANTHROPIC_API_KEY." >&2
fi

echo "Starting Codex dev environment..."
echo "Services: ${SERVICES:-all}"
echo ""

# shellcheck disable=SC2086
docker compose up ${COMPOSE_FLAGS} ${SERVICES}
