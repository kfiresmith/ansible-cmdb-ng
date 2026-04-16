#!/bin/sh

set -eu

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname "$0")" && pwd)
ROOT_DIR=$(CDPATH= cd -- "$SCRIPT_DIR/.." && pwd)
MODE="${1:-all}"

run_unit() {
    cd "$ROOT_DIR"
    PYTHONPATH="${PYTHONPATH:-src}" python3 -m unittest discover -s test -p '*.py'
}

run_compileall() {
    cd "$ROOT_DIR"
    python3 -m compileall src
}

run_install() {
    cd "$ROOT_DIR"
    ./scripts/verify-install.sh all
}

case "$MODE" in
    all)
        run_unit
        run_compileall
        run_install
        ;;
    unit)
        run_unit
        ;;
    compileall)
        run_compileall
        ;;
    install)
        run_install
        ;;
    *)
        echo "Usage: $0 [all|unit|compileall|install]" >&2
        exit 1
        ;;
esac
