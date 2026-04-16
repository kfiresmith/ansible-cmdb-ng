#!/bin/sh

set -eu

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname "$0")" && pwd)
ROOT_DIR=$(CDPATH= cd -- "$SCRIPT_DIR/.." && pwd)
MODE="${1:-all}"

case "$MODE" in
    all|editable|wheel)
        ;;
    *)
        echo "Usage: $0 [all|editable|wheel]" >&2
        exit 1
        ;;
esac

if ! command -v python3 >/dev/null 2>&1; then
    echo "python3 is required" >&2
    exit 1
fi

TMP_ROOT=$(mktemp -d /tmp/ansible-cmdb-ng-verify.XXXXXX)
trap 'rm -rf "$TMP_ROOT"' EXIT INT TERM

WHEEL_DIR="$TMP_ROOT/dist"
mkdir -p "$WHEEL_DIR"

run_smoke_checks() {
    VENV_DIR="$1"
    LABEL="$2"
    REPORT_DIR="$TMP_ROOT/$LABEL-report"

    mkdir -p "$REPORT_DIR"
    # shellcheck disable=SC1091
    . "$VENV_DIR/bin/activate"

    ansible-cmdb-ng --version
    ansible-cmdb-ng --help >/dev/null
    python3 -c "import ansiblecmdb_ng; print(ansiblecmdb_ng.__version__)"

    ansible-cmdb-ng "$ROOT_DIR/example/out" > "$REPORT_DIR/overview.html"
    test -s "$REPORT_DIR/overview.html"

    ansible-cmdb-ng -i "$ROOT_DIR/example/hosts" "$ROOT_DIR/example/out" > "$REPORT_DIR/inventory-overview.html"
    test -s "$REPORT_DIR/inventory-overview.html"

    deactivate
}

verify_editable() {
    VENV_DIR="$TMP_ROOT/editable-venv"
    python3 -m venv --system-site-packages "$VENV_DIR"
    # shellcheck disable=SC1091
    . "$VENV_DIR/bin/activate"
    python3 -m pip install --no-build-isolation -e "$ROOT_DIR" >/dev/null
    deactivate

    run_smoke_checks "$VENV_DIR" "editable"
}

verify_wheel() {
    VENV_DIR="$TMP_ROOT/wheel-venv"
    python3 -m pip wheel --no-deps --no-build-isolation "$ROOT_DIR" -w "$WHEEL_DIR" >/dev/null
    WHEEL_PATH=$(find "$WHEEL_DIR" -maxdepth 1 -name 'ansible_cmdb_ng-*.whl' | head -n 1)
    if [ -z "$WHEEL_PATH" ]; then
        echo "Wheel build did not produce an ansible_cmdb_ng wheel" >&2
        exit 1
    fi

    python3 -m venv --system-site-packages "$VENV_DIR"
    # shellcheck disable=SC1091
    . "$VENV_DIR/bin/activate"
    python3 -m pip install "$WHEEL_PATH" >/dev/null
    deactivate

    run_smoke_checks "$VENV_DIR" "wheel"
}

case "$MODE" in
    all)
        verify_editable
        verify_wheel
        ;;
    editable)
        verify_editable
        ;;
    wheel)
        verify_wheel
        ;;
esac

echo "Install verification passed for mode: $MODE"
