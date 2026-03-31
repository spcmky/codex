#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
SAMPLE_DIR="${PROJECT_ROOT}/samples"

API_BASE="${CODEX_API_BASE:-http://localhost:8080}"
UPLOAD_URL="${API_BASE}/api/v1/documents"

usage() {
    echo "Usage: $(basename "$0") [OPTIONS] [PDF_FILE...]"
    echo ""
    echo "Upload PDF files to the running Codex API for demo/testing."
    echo ""
    echo "If no files are specified, uploads all PDFs from the samples/ directory."
    echo ""
    echo "Options:"
    echo "  -u, --url URL   API base URL (default: http://localhost:8080)"
    echo "  -h, --help      Show this help message"
    echo ""
    echo "Environment:"
    echo "  CODEX_API_BASE   Override the API base URL"
    echo ""
    echo "Examples:"
    echo "  $(basename "$0")                       # Upload all samples/*.pdf"
    echo "  $(basename "$0") report.pdf spec.pdf   # Upload specific files"
    echo "  $(basename "$0") -u http://api:8080    # Use custom API URL"
}

FILES=()

while [[ $# -gt 0 ]]; do
    case $1 in
        -u|--url)
            API_BASE="$2"
            UPLOAD_URL="${API_BASE}/api/v1/documents"
            shift 2
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        -*)
            echo "Error: Unknown option $1" >&2
            usage >&2
            exit 1
            ;;
        *)
            FILES+=("$1")
            shift
            ;;
    esac
done

# Check that the API is reachable
echo "Checking API health at ${API_BASE}..."
if ! curl -sf "${API_BASE}/api/v1/health" > /dev/null 2>&1; then
    echo "Error: API is not reachable at ${API_BASE}" >&2
    echo "Make sure the backend is running (./scripts/dev.sh)" >&2
    exit 1
fi
echo "API is healthy."
echo ""

# If no files specified, find all PDFs in samples/
if [ ${#FILES[@]} -eq 0 ]; then
    if [ ! -d "$SAMPLE_DIR" ]; then
        echo "Error: No files specified and samples/ directory not found." >&2
        echo "Create a samples/ directory with PDF files, or pass files as arguments." >&2
        exit 1
    fi

    while IFS= read -r -d '' file; do
        FILES+=("$file")
    done < <(find "$SAMPLE_DIR" -name '*.pdf' -type f -print0 | sort -z)

    if [ ${#FILES[@]} -eq 0 ]; then
        echo "Error: No PDF files found in ${SAMPLE_DIR}/" >&2
        exit 1
    fi
fi

# Upload each file
SUCCESS=0
FAILED=0

for pdf in "${FILES[@]}"; do
    if [ ! -f "$pdf" ]; then
        echo "SKIP: ${pdf} (file not found)"
        FAILED=$((FAILED + 1))
        continue
    fi

    filename="$(basename "$pdf")"
    echo -n "Uploading ${filename}... "

    response=$(curl -sf -w "\n%{http_code}" \
        -X POST "${UPLOAD_URL}" \
        -F "file=@${pdf}" \
        2>&1) || true

    http_code=$(echo "$response" | tail -1)
    body=$(echo "$response" | sed '$d')

    if [ "$http_code" = "201" ]; then
        echo "OK"
        echo "  ${body}"
        SUCCESS=$((SUCCESS + 1))
    else
        echo "FAILED (HTTP ${http_code})"
        echo "  ${body}" >&2
        FAILED=$((FAILED + 1))
    fi
done

echo ""
echo "Done. ${SUCCESS} uploaded, ${FAILED} failed."

if [ "$FAILED" -gt 0 ]; then
    exit 1
fi
