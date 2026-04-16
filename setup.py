#!/usr/bin/env python3

import os
from pathlib import Path

from setuptools import find_packages, setup


ROOT = Path(__file__).resolve().parent


def read_text(path):
    return (ROOT / path).read_text(encoding="utf8")


def normalize_version(version):
    if version == "MASTER":
        return "0.dev0+master"
    return version


setup(
    name="ansible-cmdb-ng",
    version=normalize_version(
        os.environ.get("ANSIBLE_CMDB_NG_BUILD_VERSION")
        or read_text("src/ansiblecmdb_ng/data/VERSION").strip()
    ),
    license="GPLv3",
    description="Generate CMDB-style reports from Ansible fact gathering output",
    long_description=read_text("README.md"),
    long_description_content_type="text/markdown",
    url="https://gitlab-internal.whoi.edu/information-services/is-linux/ansible-cmdb-ng",
    author="ansible-cmdb-ng contributors",
    package_dir={"": "src"},
    packages=find_packages("src"),
    include_package_data=True,
    package_data={
        "ansiblecmdb_ng": [
            "data/VERSION",
            "data/tpl/*",
            "data/static/images/*",
            "data/static/js/*",
            "_vendor/*",
            "_vendor/mako/*",
            "_vendor/mako/ext/*",
            "_vendor/yaml/*",
            "_vendor/yaml3/*",
        ]
    },
    zip_safe=False,
    python_requires=">=3.8",
    install_requires=[],
    entry_points={"console_scripts": ["ansible-cmdb-ng = ansiblecmdb_ng.cli:main"]},
    classifiers=[
        "Development Status :: 5 - Production/Stable",
        "Environment :: Console",
        "Intended Audience :: Developers",
        "Intended Audience :: Information Technology",
        "Intended Audience :: System Administrators",
        "License :: OSI Approved :: GNU General Public License v3 (GPLv3)",
        "Natural Language :: English",
        "Operating System :: POSIX",
        "Programming Language :: Python",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Programming Language :: Python :: 3.13",
        "Topic :: System :: Installation/Setup",
        "Topic :: System :: Systems Administration",
        "Topic :: Utilities",
    ],
)
