from pathlib import Path

try:
    from importlib import metadata
except ImportError:  # pragma: no cover
    import importlib_metadata as metadata


PACKAGE_NAME = "ansible-cmdb-ng"
PROJECT_URL = "https://gitlab-internal.whoi.edu/information-services/is-linux/ansible-cmdb-ng"


def _file_version():
    version_file = Path(__file__).resolve().parent / "data" / "VERSION"
    with version_file.open("r", encoding="utf8") as fh:
        return fh.read().strip()


def normalize_version(version):
    if version == "MASTER":
        return "0.dev0+master"
    return version


def get_version():
    try:
        return normalize_version(metadata.version(PACKAGE_NAME))
    except metadata.PackageNotFoundError:
        return normalize_version(_file_version())
