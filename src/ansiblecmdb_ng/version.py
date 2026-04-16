import os
from pathlib import Path

try:
    from importlib import metadata
except ImportError:  # pragma: no cover
    import importlib_metadata as metadata


PACKAGE_NAME = "ansible-cmdb-ng"
PROJECT_URL = "https://gitlab-internal.whoi.edu/information-services/is-linux/ansible-cmdb-ng"
VERSION_FILE = Path(__file__).resolve().parent / "data" / "VERSION"


def _file_version():
    with VERSION_FILE.open("r", encoding="utf8") as fh:
        return fh.read().strip()


def normalize_version(version):
    if version == "MASTER":
        return "0.dev0+master"
    return version


def get_source_version():
    return normalize_version(_file_version())


def get_build_version(env=None):
    env = os.environ if env is None else env
    return normalize_version(env.get("ANSIBLE_CMDB_NG_BUILD_VERSION") or _file_version())


def get_version():
    try:
        return normalize_version(metadata.version(PACKAGE_NAME))
    except metadata.PackageNotFoundError:
        return get_source_version()
