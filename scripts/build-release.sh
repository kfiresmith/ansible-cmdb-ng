#!/bin/sh

set -eu

PROG="ansible-cmdb-ng"
SCRIPT_DIR=$(CDPATH= cd -- "$(dirname "$0")" && pwd)
ROOT_DIR=$(CDPATH= cd -- "$SCRIPT_DIR/.." && pwd)
DIST_DIR="$ROOT_DIR/dist"
BUILD_DIR="$ROOT_DIR/build/release"

MODE="${1:-all}"

case "$MODE" in
    all|wheel|deb)
        ;;
    *)
        echo "Usage: $0 [all|wheel|deb]" >&2
        exit 1
        ;;
esac

PY_VERSION=$(
    cd "$ROOT_DIR"
    PYTHONPATH=src python3 - <<'PY'
from ansiblecmdb_ng.version import get_source_version
print(get_source_version())
PY
)

mkdir -p "$DIST_DIR"

BUILD_REVISION=$(
    python3 - <<'PY' "$PY_VERSION" "$DIST_DIR" "${ANSIBLE_CMDB_NG_BUILD_REVISION:-}"
import os
import re
import sys

source_version = sys.argv[1]
dist_dir = sys.argv[2]
override = sys.argv[3].strip()

if override:
    value = override
    if value.startswith("r"):
        value = value[1:]
    revision = int(value)
    print(f"r{revision}")
    raise SystemExit

base_version = source_version
if "+" in source_version:
    public, local = source_version.split("+", 1)
    if local == "master":
        base_version = public

wheel_pattern = re.compile(re.escape(base_version) + r"\+r(\d+)")
deb_base_version = base_version.replace(".dev", "~dev", 1)
deb_pattern = re.compile(re.escape(deb_base_version) + r"\+r(\d+)")

highest = 0
if os.path.isdir(dist_dir):
    for name in os.listdir(dist_dir):
        for pattern in (wheel_pattern, deb_pattern):
            match = pattern.search(name)
            if match:
                highest = max(highest, int(match.group(1)))

print(f"r{highest + 1}")
PY
)

BUILD_VERSION=$(
    python3 - <<'PY' "$PY_VERSION" "$BUILD_REVISION"
import sys

base_version = sys.argv[1]
build_revision = sys.argv[2]

if "+" in base_version:
    public, local = base_version.split("+", 1)
    if local == "master":
        print(f"{public}+{build_revision}")
    else:
        print(f"{public}+{local}.{build_revision}")
else:
    print(f"{base_version}+{build_revision}")
PY
)

DEB_VERSION=$(
    python3 - <<'PY' "$BUILD_VERSION"
import sys

version = sys.argv[1]
if ".dev" in version:
    version = version.replace(".dev", "~dev", 1)
print(version)
PY
)

build_wheel() {
    ANSIBLE_CMDB_NG_BUILD_VERSION="$BUILD_VERSION" \
        python3 -m pip wheel --no-deps --no-build-isolation "$ROOT_DIR" -w "$DIST_DIR"
}

build_deb() {
    DEB_ROOT="$BUILD_DIR/${PROG}_${DEB_VERSION}_all"

    rm -rf "$DEB_ROOT"
    mkdir -p "$DEB_ROOT/DEBIAN"
    mkdir -p "$DEB_ROOT/usr/bin"
    mkdir -p "$DEB_ROOT/usr/lib/$PROG"
    mkdir -p "$DEB_ROOT/usr/share/doc/$PROG"
    mkdir -p "$DEB_ROOT/usr/share/man/man1"

    cp -a "$ROOT_DIR/src/." "$DEB_ROOT/usr/lib/$PROG/"
    printf '%s\n' "$BUILD_VERSION" > "$DEB_ROOT/usr/lib/$PROG/ansiblecmdb_ng/data/VERSION"
    find "$DEB_ROOT/usr/lib/$PROG" -type d -name '__pycache__' -exec rm -rf {} +
    find "$DEB_ROOT/usr/lib/$PROG" -name '*.pyc' -delete
    find "$DEB_ROOT/usr/lib/$PROG" -name '*.pyo' -delete
    find "$DEB_ROOT/usr/lib/$PROG" -type d -name '*.egg-info' -exec rm -rf {} +
    cp "$ROOT_DIR/README.md" "$DEB_ROOT/usr/share/doc/$PROG/"
    cp "$ROOT_DIR/LICENSE" "$DEB_ROOT/usr/share/doc/$PROG/"
    cp "$ROOT_DIR/contrib/debian/copyright" "$DEB_ROOT/usr/share/doc/$PROG/"
    cp "$ROOT_DIR/contrib/debian/changelog" "$DEB_ROOT/usr/share/doc/$PROG/changelog"
    cp "$ROOT_DIR/contrib/ansible-cmdb-ng.man.1" "$DEB_ROOT/usr/share/man/man1/ansible-cmdb-ng.1"

    sed "s/%%MASTER%%/$DEB_VERSION/g" \
        "$ROOT_DIR/contrib/debian/DEBIAN/control" > "$DEB_ROOT/DEBIAN/control"
    sed "s/%%VERSION%%/$DEB_VERSION/g" \
        "$ROOT_DIR/contrib/debian/changelog" > "$DEB_ROOT/usr/share/doc/$PROG/changelog"

    gzip -9 "$DEB_ROOT/usr/share/doc/$PROG/changelog"
    gzip -9 "$DEB_ROOT/usr/share/man/man1/ansible-cmdb-ng.1"

    cat > "$DEB_ROOT/usr/bin/ansible-cmdb-ng" <<EOF
#!/bin/sh
PYTHONPATH="/usr/lib/$PROG\${PYTHONPATH:+:\$PYTHONPATH}" exec python3 "/usr/lib/$PROG/ansible-cmdb-ng.py" "\$@"
EOF
    chmod 0755 "$DEB_ROOT/usr/bin/ansible-cmdb-ng"

    fakeroot dpkg-deb --build "$DEB_ROOT" "$DIST_DIR/${PROG}_${DEB_VERSION}_all.deb" >/dev/null
}

case "$MODE" in
    all)
        build_wheel
        build_deb
        ;;
    wheel)
        build_wheel
        ;;
    deb)
        build_deb
        ;;
esac

echo "Built release artifacts in $DIST_DIR"
echo "Build version: $BUILD_VERSION"
echo "Build revision: $BUILD_REVISION"
